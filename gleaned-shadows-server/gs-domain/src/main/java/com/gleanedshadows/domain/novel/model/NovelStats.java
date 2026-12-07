package com.gleanedshadows.domain.novel.model;

public record NovelStats(int wordCount, int chapterCount, Long latestChapterId,
                         Integer latestChapterSeq, String latestChapterTitle) {
}
