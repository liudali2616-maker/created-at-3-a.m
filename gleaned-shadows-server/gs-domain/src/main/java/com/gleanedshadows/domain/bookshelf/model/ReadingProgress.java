package com.gleanedshadows.domain.bookshelf.model;

import java.time.LocalDateTime;

public record ReadingProgress(Long id, Long memberId, Long novelId, Long chapterId,
                              int chapterSeq, int percent, LocalDateTime updatedAt) {
}
