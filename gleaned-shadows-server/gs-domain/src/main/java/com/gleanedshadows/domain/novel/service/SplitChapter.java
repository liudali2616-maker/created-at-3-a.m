package com.gleanedshadows.domain.novel.service;

public record SplitChapter(String tempId, String title, String content, int wordCount, String preview) {

    public static SplitChapter create(int index, String title, String content) {
        int wordCount = WordCounter.count(content);
        String flattened = content.replace('\n', ' ').replaceAll("\\s+", " ").trim();
        String preview = flattened.length() <= 80 ? flattened : flattened.substring(0, 80);
        return new SplitChapter("c" + index, title, content, wordCount, preview);
    }

    public SplitChapter withTempId(int index) {
        return new SplitChapter("c" + index, title, content, wordCount, preview);
    }
}
