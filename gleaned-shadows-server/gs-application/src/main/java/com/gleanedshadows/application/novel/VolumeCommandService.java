package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.dto.VolumeDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.domain.novel.model.Volume;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.domain.novel.repository.VolumeRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class VolumeCommandService {

    private final NovelRepository novelRepository;
    private final VolumeRepository volumeRepository;
    private final ChapterRepository chapterRepository;

    public VolumeCommandService(NovelRepository novelRepository, VolumeRepository volumeRepository,
                                ChapterRepository chapterRepository) {
        this.novelRepository = novelRepository;
        this.volumeRepository = volumeRepository;
        this.chapterRepository = chapterRepository;
    }

    @Transactional
    public VolumeDTO create(Long novelId, String title) {
        if (novelRepository.findById(novelId).isEmpty()) {
            throw new BizException(ErrorCode.NOT_FOUND, "小说不存在", null);
        }
        String safeTitle = normalizeTitle(title);
        if (volumeRepository.findByNovelIdAndTitle(novelId, safeTitle).isPresent()) {
            throw new BizException(ErrorCode.CONFLICT, "卷名已存在", null);
        }
        int seq = volumeRepository.maxSeq(novelId) + 1;
        Volume volume = new Volume(Ids.nextId(), novelId, seq, safeTitle,
                LocalDateTime.now(), LocalDateTime.now());
        volumeRepository.insert(volume);
        return VolumeQueryService.toDTO(volume, 0);
    }

    @Transactional
    public VolumeDTO rename(Long novelId, Long volumeId, String title) {
        Volume volume = getOrThrow(novelId, volumeId);
        String safeTitle = normalizeTitle(title);
        volumeRepository.findByNovelIdAndTitle(novelId, safeTitle)
                .filter(existing -> !existing.id().equals(volumeId))
                .ifPresent(existing -> {
                    throw new BizException(ErrorCode.CONFLICT, "卷名已存在", null);
                });
        if (!safeTitle.equals(volume.title())) {
            volumeRepository.updateTitle(volumeId, safeTitle);
        }
        return VolumeQueryService.toDTO(volume, countChapters(novelId, volumeId));
    }

    /**
     * 删除卷：卷内章节不删除，仅解除归属并保持整体顺序不变。
     */
    @Transactional
    public void delete(Long novelId, Long volumeId) {
        getOrThrow(novelId, volumeId);
        chapterRepository.clearVolume(volumeId);
        volumeRepository.deleteById(volumeId);
        volumeRepository.renumber(novelId);
    }

    private int countChapters(Long novelId, Long volumeId) {
        return (int) chapterRepository.findByNovelId(novelId).stream()
                .filter(chapter -> volumeId.equals(chapter.volumeId()))
                .count();
    }

    private Volume getOrThrow(Long novelId, Long volumeId) {
        return volumeRepository.findById(volumeId)
                .filter(volume -> volume.novelId().equals(novelId))
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "卷不存在", null));
    }

    private String normalizeTitle(String title) {
        String safeTitle = title == null ? "" : title.trim();
        if (safeTitle.isEmpty()) {
            throw new BizException(ErrorCode.BAD_REQUEST, "卷名不能为空", null);
        }
        if (safeTitle.length() > 60) {
            throw new BizException(ErrorCode.BAD_REQUEST, "卷名不超过 60 字", null);
        }
        return safeTitle;
    }
}
