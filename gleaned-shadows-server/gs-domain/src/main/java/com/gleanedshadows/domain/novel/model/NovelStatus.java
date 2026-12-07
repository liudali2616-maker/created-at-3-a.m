package com.gleanedshadows.domain.novel.model;

public enum NovelStatus {

    DRAFT,
    PUBLISHED,
    OFFLINE;

    public boolean isVisible() {
        return this == PUBLISHED;
    }
}
