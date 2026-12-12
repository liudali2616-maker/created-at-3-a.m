package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.novel.model.Volume;
import com.gleanedshadows.domain.novel.repository.VolumeRepository;
import com.gleanedshadows.infrastructure.persistence.converter.VolumeConverter;
import com.gleanedshadows.infrastructure.persistence.entity.VolumeDO;
import com.gleanedshadows.infrastructure.persistence.mapper.VolumeMapper;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class VolumeRepositoryImpl implements VolumeRepository {

    private final VolumeMapper volumeMapper;

    public VolumeRepositoryImpl(VolumeMapper volumeMapper) {
        this.volumeMapper = volumeMapper;
    }

    @Override
    public void insert(Volume volume) {
        volumeMapper.insert(VolumeConverter.toDO(volume));
    }

    @Override
    public void updateTitle(Long volumeId, String title) {
        volumeMapper.update(null, Wrappers.<VolumeDO>lambdaUpdate()
                .eq(VolumeDO::getId, volumeId)
                .set(VolumeDO::getTitle, title)
                .set(VolumeDO::getUpdatedAt, LocalDateTime.now()));
    }

    @Override
    public void deleteById(Long volumeId) {
        volumeMapper.deleteById(volumeId);
    }

    @Override
    public void deleteByNovelId(Long novelId) {
        volumeMapper.delete(Wrappers.<VolumeDO>lambdaQuery().eq(VolumeDO::getNovelId, novelId));
    }

    @Override
    public List<Volume> findByNovelId(Long novelId) {
        return volumeMapper.selectList(Wrappers.<VolumeDO>lambdaQuery()
                        .eq(VolumeDO::getNovelId, novelId)
                        .orderByAsc(VolumeDO::getSeq))
                .stream()
                .map(VolumeConverter::toDomain)
                .toList();
    }

    @Override
    public Optional<Volume> findById(Long volumeId) {
        return Optional.ofNullable(volumeMapper.selectById(volumeId)).map(VolumeConverter::toDomain);
    }

    @Override
    public Optional<Volume> findByNovelIdAndTitle(Long novelId, String title) {
        List<VolumeDO> records = volumeMapper.selectList(Wrappers.<VolumeDO>lambdaQuery()
                .eq(VolumeDO::getNovelId, novelId)
                .eq(VolumeDO::getTitle, title)
                .last("LIMIT 1"));
        return records.stream().findFirst().map(VolumeConverter::toDomain);
    }

    @Override
    public int maxSeq(Long novelId) {
        List<VolumeDO> records = volumeMapper.selectList(Wrappers.<VolumeDO>lambdaQuery()
                .eq(VolumeDO::getNovelId, novelId)
                .orderByDesc(VolumeDO::getSeq)
                .last("LIMIT 1"));
        return records.stream().findFirst().map(VolumeDO::getSeq).orElse(0);
    }

    @Override
    public void renumber(Long novelId) {
        List<Volume> volumes = findByNovelId(novelId);
        int expected = 1;
        for (Volume volume : volumes) {
            if (volume.seq() != expected) {
                volumeMapper.update(null, Wrappers.<VolumeDO>lambdaUpdate()
                        .eq(VolumeDO::getId, volume.id())
                        .set(VolumeDO::getSeq, expected)
                        .set(VolumeDO::getUpdatedAt, LocalDateTime.now()));
            }
            expected++;
        }
    }
}
