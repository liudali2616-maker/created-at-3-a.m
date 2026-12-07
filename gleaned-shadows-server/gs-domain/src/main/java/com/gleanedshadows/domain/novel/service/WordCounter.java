package com.gleanedshadows.domain.novel.service;

public final class WordCounter {

    private WordCounter() {
    }

    public static int count(String text) {
        if (text == null || text.isEmpty()) {
            return 0;
        }
        return (int) text.codePoints().filter(codePoint -> !Character.isWhitespace(codePoint)).count();
    }
}
