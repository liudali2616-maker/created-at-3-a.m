package com.gleanedshadows.domain.novel.model;

import java.time.LocalDateTime;

/**
 * 卷：小说下的有序章节分组。
 */
public record Volume(Long id, Long novelId, int seq, String title,
                     LocalDateTime createdAt, LocalDateTime updatedAt) {
}
