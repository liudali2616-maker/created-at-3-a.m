package com.gleanedshadows.application.novel.command;

public record CreateChapterCmd(String title, String content, Long volumeId) {
}
