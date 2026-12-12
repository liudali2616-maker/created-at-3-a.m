package com.gleanedshadows.interfaces.app.request;

import jakarta.validation.constraints.NotNull;

/**
 * 阅读进度上报请求体。
 */
public record SaveProgressRequest(
        @NotNull(message = "novelId 不能为空")
        Long novelId,
        @NotNull(message = "chapterId 不能为空")
        Long chapterId
) {
}
