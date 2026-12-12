package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotEmpty;

import java.util.List;

/**
 * 章节拖拽排序请求体：ids 为全书章节的完整顺序。
 */
public record ChapterOrderRequest(
        @NotEmpty(message = "排序列表不能为空")
        List<Long> ids
) {
}
