package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotBlank;

/**
 * 小程序创作入口票据登录请求。
 */
public record CreatorLoginRequest(@NotBlank(message = "ticket 不能为空") String ticket) {
}
