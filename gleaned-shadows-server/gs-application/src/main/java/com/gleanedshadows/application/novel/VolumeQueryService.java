package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.dto.VolumeDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.model.Volume;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.domain.novel.repository.VolumeRepository;
import org.springframework.stereotype.Service;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class VolumeQueryService {

    private final NovelRepository novelRepository;
    private final VolumeRepository volumeRepository;
    private final ChapterRepository chapterRepository;

    public VolumeQueryService(NovelRepository novelRepository, VolumeRepository volumeRepository,
                              ChapterRepository chapterRepository) {
        this.novelRepository = novelRepository;
        this.volumeRepository = volumeRepository;
        this.chapterRepository = chapterRepository;
    }

    public List<VolumeDTO> list(Long novelId) {
        if (novelRepository.findById(novelId).isEmpty()) {
            throw new BizException(ErrorCode.NOT_FOUND, "小说不存在", null);
        }
        return buildList(novelId);
    }

    /**
     * 用户端目录：小说必须已发布。
     */
    public List<VolumeDTO> publicList(Long novelId) {
        novelRepository.findById(novelId)
                .filter(novel -> novel.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        return buildList(novelId);
    }

    private List<VolumeDTO> buildList(Long novelId) {
        List<Volume> volumes = volumeRepository.findByNovelId(novelId);
        if (volumes.isEmpty()) {
            return List.of();
        }
        Map<Long, Integer> counters = new HashMap<>();
        for (Chapter chapter : chapterRepository.findByNovelId(novelId)) {
            if (chapter.volumeId() != null) {
                counters.merge(chapter.volumeId(), 1, Integer::sum);
            }
        }
        return volumes.stream()
                .map(volume -> toDTO(volume, counters.getOrDefault(volume.id(), 0)))
                .toList();
    }

    static VolumeDTO toDTO(Volume volume, int chapterCount) {
        return new VolumeDTO(volume.id(), volume.novelId(), volume.seq(), volume.title(),
                chapterCount, volume.createdAt(), volume.updatedAt());
    }
}
