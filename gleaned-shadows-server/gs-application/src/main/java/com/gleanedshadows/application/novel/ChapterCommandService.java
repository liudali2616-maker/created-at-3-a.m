package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.command.CreateChapterCmd;
import com.gleanedshadows.application.novel.command.UpdateChapterCmd;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.domain.novel.model.ChapterDraft;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStats;
import com.gleanedshadows.domain.novel.model.Volume;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.domain.novel.repository.VolumeRepository;
import com.gleanedshadows.domain.novel.service.WordCounter;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

@Service
public class ChapterCommandService {

    private final NovelRepository novelRepository;
    private final ChapterRepository chapterRepository;
    private final VolumeRepository volumeRepository;

    public ChapterCommandService(NovelRepository novelRepository, ChapterRepository chapterRepository,
                                 VolumeRepository volumeRepository) {
        this.novelRepository = novelRepository;
        this.chapterRepository = chapterRepository;
        this.volumeRepository = volumeRepository;
    }

    @Transactional
    public ChapterDetailDTO create(Long novelId, CreateChapterCmd cmd) {
        Novel novel = getNovel(novelId);
        String content = TextUtils.trimToEmpty(cmd.content());
        if (content.isEmpty()) {
            throw new BizException(ErrorCode.BAD_REQUEST, "正文不能为空", null);
        }
        Long volumeId = checkVolume(novelId, normalizeVolumeId(cmd.volumeId()));
        int seq = chapterRepository.maxSeq(novelId) + 1;
        String title = TextUtils.trimToEmpty(cmd.title());
        if (title.isEmpty()) {
            title = "第 " + seq + " 章";
        }
        validateTitle(title);
        int wordCount = WordCounter.count(content);
        long chapterId = Ids.nextId();
        chapterRepository.insert(novelId,
                new ChapterDraft(chapterId, volumeId, seq, title, content, wordCount));
        refreshStats(novel);
        return getDetail(novelId, chapterId);
    }

    @Transactional
    public ChapterDetailDTO update(Long novelId, Long chapterId, UpdateChapterCmd cmd) {
        Novel novel = getNovel(novelId);
        ChapterDetail detail = getDetailOrThrow(novelId, chapterId);
        boolean changed = false;
        if (cmd.title() != null) {
            String title = cmd.title().trim();
            if (title.isEmpty()) {
                throw new BizException(ErrorCode.BAD_REQUEST, "章节标题不能为空", null);
            }
            validateTitle(title);
            if (!title.equals(detail.title())) {
                chapterRepository.updateTitle(chapterId, title);
                changed = true;
            }
        }
        if (cmd.content() != null) {
            if (cmd.content().isBlank()) {
                throw new BizException(ErrorCode.BAD_REQUEST, "正文不能为空", null);
            }
            if (!cmd.content().equals(detail.content())) {
                chapterRepository.updateContent(chapterId, cmd.content(),
                        WordCounter.count(cmd.content()));
                changed = true;
            }
        }
        if (cmd.volumeId() != null) {
            Long volumeId = checkVolume(novelId, normalizeVolumeId(cmd.volumeId()));
            if (volumeId == null ? detail.volumeId() != null : !volumeId.equals(detail.volumeId())) {
                chapterRepository.updateVolume(chapterId, volumeId);
                changed = true;
            }
        }
        if (changed) {
            refreshStats(novel);
        }
        return getDetail(novelId, chapterId);
    }

    @Transactional
    public void delete(Long novelId, Long chapterId) {
        Novel novel = getNovel(novelId);
        getMetaOrThrow(novelId, chapterId);
        chapterRepository.deleteById(chapterId);
        chapterRepository.renumber(novelId);
        refreshStats(novel);
    }

    /**
     * 拖拽排序：ids 必须是该小说全部章节的一个排列。
     */
    @Transactional
    public void reorder(Long novelId, List<Long> orderedChapterIds) {
        Novel novel = getNovel(novelId);
        List<Chapter> chapters = chapterRepository.findByNovelId(novelId);
        if (chapters.isEmpty() || orderedChapterIds == null || orderedChapterIds.isEmpty()) {
            throw new BizException(ErrorCode.BAD_REQUEST, "排序列表不能为空", null);
        }
        Set<Long> expected = new HashSet<>();
        for (Chapter chapter : chapters) {
            expected.add(chapter.id());
        }
        Set<Long> actual = new HashSet<>(orderedChapterIds);
        if (actual.size() != orderedChapterIds.size() || !expected.equals(actual)) {
            throw new BizException(ErrorCode.BAD_REQUEST, "排序列表与当前章节不一致，请刷新后重试", null);
        }
        chapterRepository.reorder(novelId, orderedChapterIds);
        refreshStats(novel);
    }

    @Transactional
    public void move(Long novelId, Long chapterId, String direction) {
        Novel novel = getNovel(novelId);
        Chapter current = getMetaOrThrow(novelId, chapterId);
        String safeDirection = TextUtils.trimToEmpty(direction).toUpperCase(Locale.ROOT);
        int delta = switch (safeDirection) {
            case "UP" -> -1;
            case "DOWN" -> 1;
            default -> throw new BizException(ErrorCode.BAD_REQUEST, "direction 仅支持 UP / DOWN", null);
        };
        int neighbourSeq = current.seq() + delta;
        Chapter neighbour = chapterRepository.findByNovelIdAndSeq(novelId, neighbourSeq)
                .orElseThrow(() -> new BizException(ErrorCode.BAD_REQUEST,
                        delta < 0 ? "已经是第一章" : "已经是最后一章", null));
        chapterRepository.swapSeq(novelId, chapterId, neighbour.id());
        refreshStats(novel);
    }

    private void refreshStats(Novel novel) {
        List<Chapter> chapters = chapterRepository.findByNovelId(novel.id());
        int wordCount = 0;
        Chapter latest = null;
        for (Chapter chapter : chapters) {
            wordCount += chapter.wordCount();
            if (latest == null || chapter.seq() > latest.seq()) {
                latest = chapter;
            }
        }
        NovelStats stats = new NovelStats(wordCount, chapters.size(),
                latest == null ? null : latest.id(),
                latest == null ? null : latest.seq(),
                latest == null ? null : latest.title());
        novel.applyImport(stats);
        if (!novelRepository.update(novel)) {
            throw new BizException(ErrorCode.CONFLICT, "小说已被其他操作修改，请刷新后重试", null);
        }
    }

    private Novel getNovel(Long novelId) {
        return novelRepository.findById(novelId)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
    }

    private Chapter getMetaOrThrow(Long novelId, Long chapterId) {
        return chapterRepository.findMetaById(chapterId)
                .filter(chapter -> chapter.novelId().equals(novelId))
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
    }

    private ChapterDetail getDetailOrThrow(Long novelId, Long chapterId) {
        return chapterRepository.findDetailById(chapterId)
                .filter(detail -> detail.novelId().equals(novelId))
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
    }

    private ChapterDetailDTO getDetail(Long novelId, Long chapterId) {
        return NovelAssembler.toDTO(getDetailOrThrow(novelId, chapterId));
    }

    private void validateTitle(String title) {
        if (title.length() > 120) {
            throw new BizException(ErrorCode.BAD_REQUEST, "章节标题不超过 120 字", null);
        }
    }

    private Long checkVolume(Long novelId, Long volumeId) {
        if (volumeId == null) {
            return null;
        }
        return volumeRepository.findById(volumeId)
                .filter(volume -> volume.novelId().equals(novelId))
                .map(Volume::id)
                .orElseThrow(() -> new BizException(ErrorCode.BAD_REQUEST, "卷不存在", null));
    }

    /**
     * 小于等于 0 视为「未分卷」，null 表示未指定。
     */
    private Long normalizeVolumeId(Long volumeId) {
        return volumeId == null || volumeId <= 0 ? null : volumeId;
    }
}
