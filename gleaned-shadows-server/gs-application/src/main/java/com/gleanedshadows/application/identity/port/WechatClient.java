package com.gleanedshadows.application.identity.port;

/**
 * 微信登录端口。真实实现调用 jscode2session，mock 实现由 code 派生稳定 openId。
 */
public interface WechatClient {

    WechatSession code2Session(String code);

    record WechatSession(String openId, String unionId) {
    }
}
