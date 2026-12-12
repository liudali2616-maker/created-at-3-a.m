package com.gleanedshadows.application.novel.dto;

import java.time.LocalDateTime;

public record ChapterDetailDTO(Long id, Long novelId, Long volumeId, int seq, String title, int wordCount,
                               String content, LocalDateTime createdAt, LocalDateTime updatedAt) {
}
