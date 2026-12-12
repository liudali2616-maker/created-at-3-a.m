package com.gleanedshadows.application.novel.dto;

import java.time.LocalDateTime;

public record ChapterDTO(Long id, Long novelId, Long volumeId, int seq, String title, int wordCount,
                         LocalDateTime createdAt, LocalDateTime updatedAt) {
}
