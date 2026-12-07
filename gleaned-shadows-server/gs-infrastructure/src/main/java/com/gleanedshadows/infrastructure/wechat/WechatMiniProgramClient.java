package com.gleanedshadows.infrastructure.wechat;

import com.gleanedshadows.application.identity.port.WechatClient;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.TextUtils;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;

import tools.jackson.databind.ObjectMapper;

/**
 * 微信小程序 jscode2session 实现。
 *
 * <p>仅在 {@code gs.wechat.mock=false} 时启用，appId/appSecret 由环境变量注入；
 * session_key 不解析、不入库、不返回。</p>
 */
public class WechatMiniProgramClient implements WechatClient {

    private static final String ENDPOINT =
            "https://api.weixin.qq.com/sns/jscode2session?appid=%s&secret=%s&js_code=%s&grant_type=authorization_code";

    private final String appId;
    private final String appSecret;
    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5))
            .build();
    private final ObjectMapper objectMapper = new ObjectMapper();

    public WechatMiniProgramClient(String appId, String appSecret) {
        if (TextUtils.isBlank(appId) || TextUtils.isBlank(appSecret)) {
            throw new IllegalStateException(
                    "gs.wechat.mock=false 时必须配置 gs.wechat.app-id 与 gs.wechat.app-secret");
        }
        this.appId = appId;
        this.appSecret = appSecret;
    }

    @Override
    public WechatSession code2Session(String code) {
        if (TextUtils.isBlank(code)) {
            throw new BizException(ErrorCode.MEMBER_UNAUTHORIZED, "微信登录 code 不能为空", null);
        }
        String url = ENDPOINT.formatted(encode(appId), encode(appSecret), encode(code.trim()));
        HttpRequest request = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(8))
                .GET()
                .build();
        HttpResponse<String> response;
        try {
            response = httpClient.send(request,
                    HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        } catch (IOException exception) {
            throw new BizException(ErrorCode.SYSTEM_ERROR, "微信登录服务暂不可用", null);
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw new BizException(ErrorCode.SYSTEM_ERROR, "微信登录请求被中断", null);
        }
        if (response.statusCode() != 200) {
            throw new BizException(ErrorCode.SYSTEM_ERROR,
                    "微信登录服务响应异常：" + response.statusCode(), null);
        }
        return parse(response.body());
    }

    @SuppressWarnings("unchecked")
    private WechatSession parse(String body) {
        Map<String, Object> payload;
        try {
            payload = objectMapper.readValue(body, Map.class);
        } catch (Exception exception) {
            throw new BizException(ErrorCode.SYSTEM_ERROR, "微信登录响应解析失败", null);
        }
        int errcode = payload.get("errcode") instanceof Number number ? number.intValue() : 0;
        if (errcode != 0) {
            throw new BizException(ErrorCode.MEMBER_UNAUTHORIZED,
                    "微信登录失败：" + payload.getOrDefault("errmsg", ""), null);
        }
        String openId = stringValue(payload.get("openid"));
        if (TextUtils.isBlank(openId)) {
            throw new BizException(ErrorCode.MEMBER_UNAUTHORIZED, "微信登录未返回 openId", null);
        }
        String unionId = stringValue(payload.get("unionid"));
        return new WechatSession(openId, TextUtils.isBlank(unionId) ? null : unionId);
    }

    private static String stringValue(Object value) {
        return value == null ? null : String.valueOf(value);
    }

    private static String encode(String value) {
        return URLEncoder.encode(value, StandardCharsets.UTF_8);
    }
}
