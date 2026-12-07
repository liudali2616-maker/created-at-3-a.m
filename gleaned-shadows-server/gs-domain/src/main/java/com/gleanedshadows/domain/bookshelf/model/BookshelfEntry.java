package com.gleanedshadows.domain.bookshelf.model;

import java.time.LocalDateTime;

public record BookshelfEntry(Long id, Long memberId, Long novelId,
                             LocalDateTime createdAt, LocalDateTime updatedAt) {
}
