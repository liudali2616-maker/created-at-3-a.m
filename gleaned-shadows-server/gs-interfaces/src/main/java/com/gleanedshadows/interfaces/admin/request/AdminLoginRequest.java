package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * 管理员登录请求体。
 */
public record AdminLoginRequest(
        @NotBlank(message = "请输入账号")
        @Size(max = 32, message = "账号长度不能超过 32")
        String username,

        @NotBlank(message = "请输入密码")
        @Size(max = 64, message = "密码长度不能超过 64")
        String password
) {
}
