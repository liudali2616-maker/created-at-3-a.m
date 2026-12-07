package com.gleanedshadows.interfaces.admin.request;

import java.util.List;

public record ImportConfirmRequest(String fileKey, Long novelId, String title, String authorName,
                                   String coverUrl, String summary, Long categoryId,
                                   List<String> tags, boolean publish,
                                   List<ImportChapterOverrideRequest> chapters) {
}
