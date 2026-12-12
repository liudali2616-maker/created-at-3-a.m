package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.infrastructure.persistence.entity.NovelDO;

import java.util.List;

public final class NovelConverter {

    private NovelConverter() {
    }

    public static Novel toDomain(NovelDO record) {
        return new Novel(record.getId(), record.getTitle(), record.getAuthorName(),
                record.getCoverUrl(), record.getSummary(), record.getCategoryId(),
                record.getAuthorMemberId(), TagCodec.decode(record.getTags()),
                NovelStatus.valueOf(record.getStatus()),
                nvl(record.getWordCount()), nvl(record.getChapterCount()), nvl(record.getViewCount()),
                nvl(record.getBookshelfCount()), record.getLatestChapterId(),
                record.getLatestChapterSeq(), record.getLatestChapterTitle(),
                record.getPublishedAt(), nvl(record.getVersion()),
                record.getDeleted() != null && record.getDeleted() == 1,
                record.getCreatedAt(), record.getUpdatedAt());
    }

    public static NovelDO toDO(Novel novel) {
        NovelDO record = new NovelDO();
        record.setId(novel.id());
        record.setTitle(novel.title());
        record.setAuthorName(novel.authorName());
        record.setCoverUrl(novel.coverUrl());
        record.setSummary(novel.summary());
        record.setCategoryId(novel.categoryId());
        record.setAuthorMemberId(novel.authorMemberId());
        record.setTags(TagCodec.encode(novel.tags()));
        record.setStatus(novel.status().name());
        record.setWordCount(novel.wordCount());
        record.setChapterCount(novel.chapterCount());
        record.setViewCount(novel.viewCount());
        record.setBookshelfCount(novel.bookshelfCount());
        record.setLatestChapterId(novel.latestChapterId());
        record.setLatestChapterSeq(novel.latestChapterSeq());
        record.setLatestChapterTitle(novel.latestChapterTitle());
        record.setPublishedAt(novel.publishedAt());
        record.setVersion(novel.version());
        record.setDeleted(novel.deleted() ? 1 : 0);
        record.setCreatedAt(novel.createdAt());
        record.setUpdatedAt(novel.updatedAt());
        return record;
    }

    public static List<String> tags(String json) {
        return TagCodec.decode(json);
    }

    private static int nvl(Integer value) {
        return value == null ? 0 : value;
    }

    private static long nvl(Long value) {
        return value == null ? 0L : value;
    }
}
