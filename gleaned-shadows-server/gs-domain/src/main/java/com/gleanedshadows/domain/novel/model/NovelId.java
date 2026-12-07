package com.gleanedshadows.domain.novel.model;

public record NovelId(Long value) {

    public NovelId {
        if (value == null || value <= 0) {
            throw new IllegalArgumentException("novelId must be positive");
        }
    }
}
