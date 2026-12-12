package com.gleanedshadows.application.novel.dto;

import java.time.LocalDateTime;

/**
 * 卷视图：chapterCount 便于小程序目录页直接展示卷内章节数。
 */
public record VolumeDTO(Long id, Long novelId, int seq, String title, int chapterCount,
                        LocalDateTime createdAt, LocalDateTime updatedAt) {
}
