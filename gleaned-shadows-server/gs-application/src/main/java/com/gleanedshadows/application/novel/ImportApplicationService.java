package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.command.ImportChapterOverride;
import com.gleanedshadows.application.novel.command.ImportConfirmCmd;
import com.gleanedshadows.application.novel.dto.ImportChapterPreviewDTO;
import com.gleanedshadows.application.novel.dto.ImportConfirmResult;
import com.gleanedshadows.application.novel.dto.ImportPreviewDTO;
import com.gleanedshadows.application.novel.port.DecodedText;
import com.gleanedshadows.application.novel.port.FileStorage;
import com.gleanedshadows.application.novel.port.TextEncodingDetector;
import com.gleanedshadows.common.context.CreatorContext;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.domain.novel.model.ChapterDraft;
import com.gleanedshadows.domain.novel.model.ImportTask;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStats;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.ImportTaskRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.domain.novel.service.ChapterSplitter;
import com.gleanedshadows.domain.novel.service.SplitChapter;
import com.gleanedshadows.domain.novel.service.SplitOptions;
import com.gleanedshadows.domain.novel.service.SplitResult;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

/**
 * 导入用例：预览只解析并暂存原文，确认时按 fileKey 重解析后入库，保证前后一致。
 *
 * <p>事务边界约束：SHA-256 哈希、编码探测、全文分章及对象存储 I/O 均在事务外执行，
 * 仅数据库写入阶段通过 {@link TransactionTemplate} 开启短事务，避免长事务占满连接池。</p>
 */
@Service
public class ImportApplicationService {

    private static final long MAX_FILE_SIZE = 20L * 1024 * 1024;
    private static final Set<String> ALLOWED_EXTENSIONS = Set.of("txt", "md", "markdown");

    private final FileStorage fileStorage;
    private final TextEncodingDetector encodingDetector;
    private final ChapterSplitter chapterSplitter;
    private final ImportTaskRepository importTaskRepository;
    private final NovelRepository novelRepository;
    private final ChapterRepository chapterRepository;
    private final CategoryRepository categoryRepository;
    private final TransactionTemplate transactionTemplate;

    public ImportApplicationService(FileStorage fileStorage, TextEncodingDetector encodingDetector,
                                    ChapterSplitter chapterSplitter,
                                    ImportTaskRepository importTaskRepository,
                                    NovelRepository novelRepository,
                                    ChapterRepository chapterRepository,
                                    CategoryRepository categoryRepository,
                                    TransactionTemplate transactionTemplate) {
        this.fileStorage = fileStorage;
        this.encodingDetector = encodingDetector;
        this.chapterSplitter = chapterSplitter;
        this.importTaskRepository = importTaskRepository;
        this.novelRepository = novelRepository;
        this.chapterRepository = chapterRepository;
        this.categoryRepository = categoryRepository;
        this.transactionTemplate = transactionTemplate;
    }

    public ImportPreviewDTO preview(String originalFileName, byte[] content, Long createdBy) {
        String fileName = safeFileName(originalFileName);
        validateFile(fileName, content);
        String fileKey = sha256(content);

        Optional<ImportTask> existingBefore = importTaskRepository.findByFileKey(fileKey);
        if (existingBefore.isPresent() && existingBefore.get().isSuccess()) {
            throw duplicate(existingBefore.get().novelId());
        }

        // 解码、分章与文件暂存均在事务外完成
        DecodedText decoded = encodingDetector.decode(content);
        SplitResult splitResult = chapterSplitter.split(decoded.text(), SplitOptions.defaults());
        if (splitResult.chapters().isEmpty()) {
            throw new BizException(ErrorCode.IMPORT_PARSE_FAILED,
                    "未解析到有效章节，请检查文件内容", null);
        }
        fileStorage.store(fileKey, content);

        // 仅任务记录落库开启短事务
        transactionTemplate.executeWithoutResult(status -> {
            Optional<ImportTask> current = importTaskRepository.findByFileKey(fileKey);
            if (current.isPresent()) {
                ImportTask task = current.get();
                if (task.isSuccess()) {
                    throw duplicate(task.novelId());
                }
                task.reparse(fileName, content.length, decoded.encoding(), splitResult.chapters().size());
                importTaskRepository.update(task);
            } else {
                ImportTask task = ImportTask.parsed(Ids.nextId(), fileKey, fileName, content.length,
                        decoded.encoding(), createdBy);
                task.markParsed(splitResult.chapters().size());
                importTaskRepository.insert(task);
            }
        });

        List<ImportChapterPreviewDTO> chapters = splitResult.chapters().stream()
                .map(chapter -> new ImportChapterPreviewDTO(chapter.tempId(), chapter.title(),
                        chapter.wordCount(), chapter.preview()))
                .toList();
        int chapterCount = chapters.size();
        int average = chapterCount == 0 ? 0 : splitResult.totalChars() / chapterCount;
        return new ImportPreviewDTO(fileKey, fileName, content.length, decoded.encoding(),
                splitResult.totalChars(), chapterCount, average,
                splitResult.warnings(), chapters);
    }

    public ImportConfirmResult confirm(ImportConfirmCmd cmd, Long createdBy) {
        if (TextUtils.isBlank(cmd.fileKey())) {
            throw new BizException(ErrorCode.BAD_REQUEST, "fileKey 不能为空", null);
        }
        ImportTask task = importTaskRepository.findByFileKey(cmd.fileKey().trim())
                .orElseThrow(() -> new BizException(ErrorCode.IMPORT_PARSE_FAILED,
                        "导入任务不存在或已过期，请重新上传", null));
        if (task.isSuccess()) {
            throw duplicate(task.novelId());
        }
        if (!task.isParsed()) {
            throw new BizException(ErrorCode.IMPORT_PARSE_FAILED,
                    "导入任务状态异常，请重新上传", null);
        }
        if (cmd.novelId() != null) {
            throw new BizException(ErrorCode.BAD_REQUEST,
                    "一期仅支持新建小说导入，novelId 将在后续版本开放", null);
        }

        NovelMetadataValidator.NovelMetadata meta = NovelMetadataValidator.normalize(
                cmd.title(), cmd.authorName(), cmd.coverUrl(), cmd.summary(),
                cmd.categoryId(), cmd.tags(), categoryRepository);
        if (novelRepository.existsByTitle(meta.title())) {
            throw new BizException(ErrorCode.CONFLICT, "书名已存在，请修改后再试", null);
        }

        // 文件读取与重解析在事务外执行，不占用数据库连接
        byte[] content;
        try {
            content = fileStorage.read(task.fileKey());
        } catch (RuntimeException exception) {
            throw new BizException(ErrorCode.IMPORT_PARSE_FAILED,
                    "原文已失效，请重新上传", null);
        }
        DecodedText decoded = encodingDetector.decode(content);
        SplitResult splitResult = chapterSplitter.split(decoded.text(), SplitOptions.defaults());

        Map<String, ImportChapterOverride> overrides = new LinkedHashMap<>();
        if (cmd.chapters() != null) {
            for (ImportChapterOverride override : cmd.chapters()) {
                if (override != null && TextUtils.isNotBlank(override.tempId())) {
                    overrides.put(override.tempId().trim(), override);
                }
            }
        }

        List<ChapterDraft> drafts = new ArrayList<>();
        int totalWords = 0;
        int seq = 0;
        for (SplitChapter chapter : splitResult.chapters()) {
            ImportChapterOverride override = overrides.get(chapter.tempId());
            if (override != null && !override.isIncluded()) {
                continue;
            }
            String title = override != null && TextUtils.isNotBlank(override.title())
                    ? override.title().trim()
                    : chapter.title();
            if (title.length() > 120) {
                throw new BizException(ErrorCode.BAD_REQUEST,
                        "章节「" + title + "」标题超过 120 字", null);
            }
            seq++;
            drafts.add(new ChapterDraft(Ids.nextId(), null, seq, title,
                    chapter.content(), chapter.wordCount()));
            totalWords += chapter.wordCount();
        }
        if (drafts.isEmpty()) {
            throw new BizException(ErrorCode.IMPORT_PARSE_FAILED,
                    "未选择任何章节，无法导入", null);
        }

        final int finalTotalWords = totalWords;
        return transactionTemplate.execute(status -> {
            if (novelRepository.existsByTitle(meta.title())) {
                throw new BizException(ErrorCode.CONFLICT, "书名已存在，请修改后再试", null);
            }
            long novelId = Ids.nextId();
            Novel novel = Novel.create(novelId, meta.title(), meta.authorName(), meta.coverUrl(),
                    meta.summary(), meta.categoryId(), meta.tags(), NovelStatus.DRAFT,
                    CreatorContext.current());
            ChapterDraft latest = drafts.get(drafts.size() - 1);
            novel.applyImport(new NovelStats(finalTotalWords, drafts.size(),
                    latest.id(), latest.seq(), latest.title()));
            if (cmd.publish()) {
                novel.publish();
            }
            novelRepository.insert(novel);
            chapterRepository.insertAll(novelId, drafts);

            if (!importTaskRepository.markSuccessIfParsed(task.id(), novelId, drafts.size())) {
                Long winnerNovelId = importTaskRepository.findByFileKey(task.fileKey())
                        .map(ImportTask::novelId)
                        .orElse(null);
                throw duplicate(winnerNovelId);
            }
            return new ImportConfirmResult(novelId, drafts.size(), finalTotalWords, novel.status().name());
        });
    }

    private void validateFile(String fileName, byte[] content) {
        if (content == null || content.length == 0) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID, "文件内容为空", null);
        }
        if (content.length > MAX_FILE_SIZE) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID, "文件不能超过 20MB", null);
        }
        int dot = fileName.lastIndexOf('.');
        String extension = dot < 0 ? "" : fileName.substring(dot + 1).toLowerCase(Locale.ROOT);
        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID,
                    "仅支持 .txt / .md / .markdown 文件", null);
        }
    }

    private String safeFileName(String originalFileName) {
        String name = TextUtils.trimToEmpty(originalFileName).replace('\\', '/');
        int slash = name.lastIndexOf('/');
        if (slash >= 0) {
            name = name.substring(slash + 1);
        }
        if (name.isEmpty()) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID, "文件名不能为空", null);
        }
        return name.length() <= 255 ? name : name.substring(name.length() - 255);
    }

    private String sha256(byte[] content) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(content));
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 不可用", exception);
        }
    }

    private BizException duplicate(Long novelId) {
        Object data = novelId == null ? null : Map.of("novelId", novelId);
        return new BizException(ErrorCode.IMPORT_DUPLICATE,
                "该文件已导入，请勿重复提交", data);
    }
}
