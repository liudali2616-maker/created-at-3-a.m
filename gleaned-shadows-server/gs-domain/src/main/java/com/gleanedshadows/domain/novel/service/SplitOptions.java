package com.gleanedshadows.domain.novel.service;

public record SplitOptions(int minChapterChars, int maxChapterChars,
                           int noTitleChunkChars, int titleMaxLength) {

    public static SplitOptions defaults() {
        return new SplitOptions(200, 20000, 3000, 60);
    }
}
