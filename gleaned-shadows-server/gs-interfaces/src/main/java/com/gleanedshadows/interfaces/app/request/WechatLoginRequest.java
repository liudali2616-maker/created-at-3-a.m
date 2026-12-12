package com.gleanedshadows.interfaces.app.request;

import jakarta.validation.constraints.NotBlank;

/**
 * 微信小程序登录请求体。
 */
public record WechatLoginRequest(
        @NotBlank(message = "登录凭证 code 不能为空")
        String code
) {
}
