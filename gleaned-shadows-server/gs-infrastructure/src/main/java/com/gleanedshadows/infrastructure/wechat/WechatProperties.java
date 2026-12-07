package com.gleanedshadows.infrastructure.wechat;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * 微信小程序登录配置。mock=true 时使用本地派生 openId，便于开发与自动化验证。
 */
@ConfigurationProperties(prefix = "gs.wechat")
public record WechatProperties(boolean mock, String appId, String appSecret) {
}
