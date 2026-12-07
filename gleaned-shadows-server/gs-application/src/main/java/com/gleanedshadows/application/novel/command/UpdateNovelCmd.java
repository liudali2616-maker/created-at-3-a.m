package com.gleanedshadows.application.novel.command;

import java.util.List;

public record UpdateNovelCmd(String title, String authorName, String coverUrl, String summary,
                             Long categoryId, List<String> tags) {
}
