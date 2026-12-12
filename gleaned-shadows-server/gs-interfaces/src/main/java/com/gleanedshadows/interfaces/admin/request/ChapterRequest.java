package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.Size;

/**
 * 章节创建/更新请求体（更新时 title/content 均可按需局部传递）。
 */
public record ChapterRequest(
        @Size(max = 120, message = "章节标题不超过 120 字")
        String title,
        String content
) {
}
