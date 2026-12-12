package com.gleanedshadows.domain.novel.repository;

import com.gleanedshadows.domain.novel.model.Volume;

import java.util.List;
import java.util.Optional;

/**
 * 卷仓储端口。
 */
public interface VolumeRepository {

    void insert(Volume volume);

    void updateTitle(Long volumeId, String title);

    void deleteById(Long volumeId);

    void deleteByNovelId(Long novelId);

    List<Volume> findByNovelId(Long novelId);

    Optional<Volume> findById(Long volumeId);

    Optional<Volume> findByNovelIdAndTitle(Long novelId, String title);

    int maxSeq(Long novelId);

    /**
     * 按当前顺序将卷序号重排为 1..N，用于删除卷后消除空号。
     */
    void renumber(Long novelId);
}
