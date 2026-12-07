package com.gleanedshadows.domain.novel.model;

import java.time.LocalDateTime;

public record Chapter(Long id, Long novelId, int seq, String title, int wordCount,
                      LocalDateTime createdAt, LocalDateTime updatedAt) {
}
