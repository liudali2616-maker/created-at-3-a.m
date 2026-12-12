package com.gleanedshadows.domain.novel.model;

import java.time.LocalDateTime;

/**
 * 章节元数据 + 正文的读取视图。
 */
public record ChapterDetail(Long id, Long novelId, Long volumeId, int seq, String title, int wordCount,
                            String content, LocalDateTime createdAt, LocalDateTime updatedAt) {
}
