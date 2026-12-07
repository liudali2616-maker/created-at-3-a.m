package com.gleanedshadows.infrastructure.wechat;

import com.gleanedshadows.application.identity.port.WechatClient;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * 微信登录客户端装配：默认 mock，生产通过 GS_WX_MOCK=false 切换真实 jscode2session。
 */
@Configuration
@EnableConfigurationProperties(WechatProperties.class)
public class WechatConfig {

    @Bean
    @ConditionalOnProperty(prefix = "gs.wechat", name = "mock", havingValue = "true",
            matchIfMissing = true)
    public WechatClient mockWechatClient() {
        return new MockWechatClient();
    }

    @Bean
    @ConditionalOnProperty(prefix = "gs.wechat", name = "mock", havingValue = "false")
    public WechatClient wechatMiniProgramClient(WechatProperties properties) {
        return new WechatMiniProgramClient(properties.appId(), properties.appSecret());
    }
}
