package com.gleanedshadows.application.novel.dto;

public record ImportConfirmResult(Long novelId, int chapterCount, int totalWords, String status) {
}
