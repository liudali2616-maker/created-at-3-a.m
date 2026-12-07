package com.gleanedshadows.interfaces.admin.request;

import java.util.List;

public record NovelRequest(String title, String authorName, String coverUrl, String summary,
                           Long categoryId, List<String> tags) {
}
