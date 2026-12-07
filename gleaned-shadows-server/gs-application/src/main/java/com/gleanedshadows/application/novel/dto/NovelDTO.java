package com.gleanedshadows.application.novel.dto;

import java.time.LocalDateTime;
import java.util.List;

public record NovelDTO(Long id, String title, String authorName, String coverUrl, String summary,
                       Long categoryId, List<String> tags, String status, int wordCount,
                       int chapterCount, long viewCount, int bookshelfCount,
                       Long latestChapterId, Integer latestChapterSeq, String latestChapterTitle,
                       LocalDateTime publishedAt, LocalDateTime createdAt, LocalDateTime updatedAt) {
}
