package com.gleanedshadows.interfaces.config;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;

/**
 * 写请求完成后清空公开缓存：管理端、创作端、书架变更都会改变公开数据，
 * 统一在这里失效，避免逐个写接口漏清。
 */
@Component
public class PublicCacheInterceptor implements HandlerInterceptor {

    private final PublicApiCache publicApiCache;

    public PublicCacheInterceptor(PublicApiCache publicApiCache) {
        this.publicApiCache = publicApiCache;
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response,
                                Object handler, Exception ex) {
        String method = request.getMethod();
        if ("GET".equals(method) || "HEAD".equals(method) || "OPTIONS".equals(method)) {
            return;
        }
        String uri = request.getRequestURI();
        if (!uri.startsWith("/api/v1/") && !uri.startsWith("/admin/v1/")) {
            return;
        }
        // 阅读进度是高频用户态写入，不影响公开目录与书籍信息
        if (uri.startsWith("/api/v1/bookshelf/progress")) {
            return;
        }
        publicApiCache.clear();
    }
}
