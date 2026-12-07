package com.gleanedshadows.application.novel.command;

public record ImportChapterOverride(String tempId, String title, Boolean included) {

    public boolean isIncluded() {
        return included == null || included;
    }
}
