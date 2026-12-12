package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.Size;

/**
 * 章节创建/更新请求体（更新时 title/content 均可按需局部传递）。
 * volumeId 为 null 表示不修改归属；小于等于 0 表示移出卷（未分卷）。
 */
public record ChapterRequest(
        @Size(max = 120, message = "章节标题不超过 120 字")
        String title,
        String content,
        Long volumeId
) {
}
