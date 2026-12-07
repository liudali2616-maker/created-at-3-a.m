package com.gleanedshadows.application.novel.dto;

import java.util.List;

public record ImportPreviewDTO(String fileKey, String fileName, long fileSize, String encoding,
                               int totalChars, int chapterCount, int averageChapterChars,
                               List<String> warnings, List<ImportChapterPreviewDTO> chapters) {
}
