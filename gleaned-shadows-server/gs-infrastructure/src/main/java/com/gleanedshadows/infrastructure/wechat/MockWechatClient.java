package com.gleanedshadows.infrastructure.wechat;

import com.gleanedshadows.application.identity.port.WechatClient;
import com.gleanedshadows.common.util.TextUtils;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/**
 * 开发/测试用微信登录：由 code 派生稳定 openId，不访问微信服务器。
 */
public class MockWechatClient implements WechatClient {

    private static final String MOCK_PREFIX = "mock_";

    @Override
    public WechatSession code2Session(String code) {
        String safeCode = TextUtils.isBlank(code) ? "guest" : code.trim();
        return new WechatSession(MOCK_PREFIX + sha256(safeCode).substring(0, 16), null);
    }

    private static String sha256(String value) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256")
                    .digest(value.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 unavailable", exception);
        }
    }
}
