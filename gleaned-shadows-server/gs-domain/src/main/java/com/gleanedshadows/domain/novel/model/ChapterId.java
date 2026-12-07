package com.gleanedshadows.domain.novel.model;

public record ChapterId(Long value) {

    public ChapterId {
        if (value == null || value <= 0) {
            throw new IllegalArgumentException("chapterId must be positive");
        }
    }
}
