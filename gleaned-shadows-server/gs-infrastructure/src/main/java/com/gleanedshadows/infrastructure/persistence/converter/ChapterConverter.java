package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.infrastructure.persistence.entity.ChapterContentDO;
import com.gleanedshadows.infrastructure.persistence.entity.ChapterDO;

public final class ChapterConverter {

    private ChapterConverter() {
    }

    public static Chapter toDomain(ChapterDO record) {
        return new Chapter(record.getId(), record.getNovelId(), record.getVolumeId(), nvl(record.getSeq()),
                record.getTitle(), nvl(record.getWordCount()),
                record.getCreatedAt(), record.getUpdatedAt());
    }

    public static ChapterDetail toDetail(ChapterDO record, ChapterContentDO content) {
        return new ChapterDetail(record.getId(), record.getNovelId(), record.getVolumeId(), nvl(record.getSeq()),
                record.getTitle(), nvl(record.getWordCount()),
                content == null ? "" : content.getContent(),
                record.getCreatedAt(), record.getUpdatedAt());
    }

    public static ChapterDO toDO(Chapter chapter) {
        ChapterDO record = new ChapterDO();
        record.setId(chapter.id());
        record.setNovelId(chapter.novelId());
        record.setVolumeId(chapter.volumeId());
        record.setSeq(chapter.seq());
        record.setTitle(chapter.title());
        record.setWordCount(chapter.wordCount());
        record.setStatus("PUBLISHED");
        record.setCreatedAt(chapter.createdAt());
        record.setUpdatedAt(chapter.updatedAt());
        return record;
    }

    private static int nvl(Integer value) {
        return value == null ? 0 : value;
    }
}
