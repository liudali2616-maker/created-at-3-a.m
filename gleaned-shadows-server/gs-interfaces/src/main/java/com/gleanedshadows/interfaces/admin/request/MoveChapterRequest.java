package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotBlank;

/**
 * 章节上下移动请求体。direction: UP / DOWN。
 */
public record MoveChapterRequest(
        @NotBlank(message = "direction 不能为空")
        String direction
) {
}
