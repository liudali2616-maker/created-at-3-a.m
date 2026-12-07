package com.gleanedshadows.domain.novel.model;

/**
 * 指向某章的轻量引用，避免聚合间持有章节实体。
 */
public record ChapterRef(Long chapterId, int seq, String title) {
}
