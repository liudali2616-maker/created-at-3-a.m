package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

/**
 * 状态切换请求体。status: 1=启用, 0=停用。
 */
public record StatusRequest(
        @NotNull(message = "status 不能为空")
        @Min(value = 0, message = "状态仅支持 0 或 1")
        @Max(value = 1, message = "状态仅支持 0 或 1")
        Integer status
) {
}
