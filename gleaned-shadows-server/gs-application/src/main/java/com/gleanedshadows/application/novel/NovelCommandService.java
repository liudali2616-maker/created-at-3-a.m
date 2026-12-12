package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.command.CreateNovelCmd;
import com.gleanedshadows.application.novel.command.UpdateNovelCmd;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.context.CreatorContext;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.domain.novel.repository.VolumeRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class NovelCommandService {

    private final NovelRepository novelRepository;
    private final ChapterRepository chapterRepository;
    private final VolumeRepository volumeRepository;
    private final CategoryRepository categoryRepository;

    public NovelCommandService(NovelRepository novelRepository, ChapterRepository chapterRepository,
                               VolumeRepository volumeRepository, CategoryRepository categoryRepository) {
        this.novelRepository = novelRepository;
        this.chapterRepository = chapterRepository;
        this.volumeRepository = volumeRepository;
        this.categoryRepository = categoryRepository;
    }

    @Transactional
    public NovelDTO create(CreateNovelCmd cmd) {
        NovelMetadataValidator.NovelMetadata meta = NovelMetadataValidator.normalize(
                cmd.title(), cmd.authorName(), cmd.coverUrl(), cmd.summary(),
                cmd.categoryId(), cmd.tags(), categoryRepository);
        if (novelRepository.existsByTitle(meta.title())) {
            throw new BizException(ErrorCode.CONFLICT, "书名已存在，请修改后再试", null);
        }
        Novel novel = Novel.create(Ids.nextId(), meta.title(), meta.authorName(), meta.coverUrl(),
                meta.summary(), meta.categoryId(), meta.tags(), NovelStatus.DRAFT,
                CreatorContext.current());
        novelRepository.insert(novel);
        return NovelAssembler.toDTO(novel);
    }

    @Transactional
    public NovelDTO update(Long id, UpdateNovelCmd cmd) {
        Novel novel = getOrThrow(id);
        NovelMetadataValidator.NovelMetadata meta = NovelMetadataValidator.normalize(
                cmd.title(), cmd.authorName(), cmd.coverUrl(), cmd.summary(),
                cmd.categoryId(), cmd.tags(), categoryRepository);
        if (!meta.title().equals(novel.title()) && novelRepository.existsByTitle(meta.title())) {
            throw new BizException(ErrorCode.CONFLICT, "书名已存在，请修改后再试", null);
        }
        novel.updateInfo(meta.title(), meta.authorName(), meta.coverUrl(), meta.summary(),
                meta.categoryId(), meta.tags());
        updateOrThrow(novel);
        return NovelAssembler.toDTO(novel);
    }

    @Transactional
    public void delete(Long id) {
        Novel novel = getOrThrow(id);
        if (!novel.canDelete()) {
            throw new BizException(ErrorCode.CONFLICT, "仅草稿或已下线状态可删除，已发布小说请先下线", null);
        }
        chapterRepository.deleteByNovelId(id);
        volumeRepository.deleteByNovelId(id);
        novelRepository.deleteById(id);
    }

    @Transactional
    public NovelDTO publish(Long id) {
        Novel novel = getOrThrow(id);
        novel.publish();
        updateOrThrow(novel);
        return NovelAssembler.toDTO(novel);
    }

    @Transactional
    public NovelDTO offline(Long id) {
        Novel novel = getOrThrow(id);
        novel.offline();
        updateOrThrow(novel);
        return NovelAssembler.toDTO(novel);
    }

    public Novel getOrThrow(Long id) {
        return novelRepository.findById(id)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
    }

    private void updateOrThrow(Novel novel) {
        if (!novelRepository.update(novel)) {
            throw new BizException(ErrorCode.CONFLICT, "小说已被其他操作修改，请刷新后重试", null);
        }
    }
}
