package com.gleanedshadows.bootstrap;

import cn.dev33.satoken.dao.SaTokenDao;
import cn.dev33.satoken.dao.SaTokenDaoDefaultImpl;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.context.jdbc.Sql;

import tools.jackson.databind.ObjectMapper;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * 双账号鉴权矩阵：无 token 401，跨体系 token 403，各自 token 200。
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Sql(scripts = "/auth-matrix-schema.sql")
class AuthMatrixTest {

    private static final String ADMIN_ME = "/admin/v1/auth/me";
    private static final String ADMIN_LOGIN = "/admin/v1/auth/login";
    private static final String MEMBER_LOGIN = "/api/v1/auth/wechat/login";
    private static final String BOOKSHELF = "/api/v1/bookshelf";

    /**
     * 测试环境不依赖外部 Redis：用内存版 SaTokenDao 覆盖 Redis 实现。
     */
    @TestConfiguration
    static class MemorySaTokenDaoConfig {

        @Bean
        @Primary
        SaTokenDao saTokenDao() {
            return new SaTokenDaoDefaultImpl();
        }
    }

    private final ObjectMapper objectMapper = new ObjectMapper();
    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5))
            .build();

    @LocalServerPort
    private int port;

    @Test
    void anonymousAndCrossAccountRequestsAreRejected() throws Exception {
        assertThat(send("GET", ADMIN_ME, null, null).statusCode()).isEqualTo(401);
        assertThat(send("GET", BOOKSHELF, null, null).statusCode()).isEqualTo(401);

        String memberToken = login(MEMBER_LOGIN, Map.of("code", "auth-matrix-member"));
        assertThat(send("GET", BOOKSHELF, memberToken, null).statusCode()).isEqualTo(200);
        assertThat(send("GET", ADMIN_ME, memberToken, null).statusCode()).isEqualTo(403);

        String adminToken = login(ADMIN_LOGIN,
                Map.of("username", "admin", "password", "Admin@123456"));
        HttpResponse<String> adminMe = send("GET", ADMIN_ME, adminToken, null);
        assertThat(adminMe.statusCode()).isEqualTo(200);
        assertThat(adminMe.body()).contains("\"username\":\"admin\"");
        assertThat(send("GET", BOOKSHELF, adminToken, null).statusCode()).isEqualTo(403);
    }

    private String login(String path, Map<String, String> payload) throws Exception {
        HttpResponse<String> response = send("POST", path, null,
                objectMapper.writeValueAsString(payload));
        assertThat(response.statusCode()).isEqualTo(200);
        Map<String, Object> body = readMap(response.body());
        Map<String, Object> data = asMap(body.get("data"));
        return String.valueOf(data.get("token"));
    }

    private HttpResponse<String> send(String method, String path, String token, String body)
            throws Exception {
        HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path))
                .timeout(Duration.ofSeconds(10))
                .header("Content-Type", "application/json");
        if (token != null) {
            builder.header("Authorization", "Bearer " + token);
        }
        builder.method(method, body == null
                ? HttpRequest.BodyPublishers.noBody()
                : HttpRequest.BodyPublishers.ofString(body, StandardCharsets.UTF_8));
        return httpClient.send(builder.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> readMap(String json) {
        return objectMapper.readValue(json, Map.class);
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> asMap(Object value) {
        return (Map<String, Object>) value;
    }
}
