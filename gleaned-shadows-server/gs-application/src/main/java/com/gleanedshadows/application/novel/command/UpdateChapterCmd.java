package com.gleanedshadows.application.novel.command;

public record UpdateChapterCmd(String title, String content, Long volumeId) {
}
