package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.novel.model.Volume;
import com.gleanedshadows.infrastructure.persistence.entity.VolumeDO;

public final class VolumeConverter {

    private VolumeConverter() {
    }

    public static Volume toDomain(VolumeDO record) {
        return new Volume(record.getId(), record.getNovelId(), nvl(record.getSeq()),
                record.getTitle(), record.getCreatedAt(), record.getUpdatedAt());
    }

    public static VolumeDO toDO(Volume volume) {
        VolumeDO record = new VolumeDO();
        record.setId(volume.id());
        record.setNovelId(volume.novelId());
        record.setSeq(volume.seq());
        record.setTitle(volume.title());
        record.setCreatedAt(volume.createdAt());
        record.setUpdatedAt(volume.updatedAt());
        return record;
    }

    private static int nvl(Integer value) {
        return value == null ? 0 : value;
    }
}
