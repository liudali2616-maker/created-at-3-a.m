package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * 分类创建/更新请求体。status: 1=启用, 0=停用。
 */
public record CategoryRequest(
        @NotBlank(message = "分类名称不能为空")
        @Size(max = 20, message = "分类名称不超过 20 字")
        String name,
        Integer sort,
        Integer status
) {
}
