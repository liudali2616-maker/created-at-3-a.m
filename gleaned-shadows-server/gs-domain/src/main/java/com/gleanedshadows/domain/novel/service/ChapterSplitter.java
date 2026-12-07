package com.gleanedshadows.domain.novel.service;

public interface ChapterSplitter {

    SplitResult split(String rawText, SplitOptions options);

    default SplitResult split(String rawText) {
        return split(rawText, SplitOptions.defaults());
    }
}
