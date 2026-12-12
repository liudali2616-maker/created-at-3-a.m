package com.gleanedshadows.interfaces.config;

import com.gleanedshadows.common.context.CreatorContext;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.web.servlet.HandlerInterceptor;

/**
 * 把创作端会话写入 {@link CreatorContext}，请求结束时清理，避免线程复用串号。
 */
public class CreatorContextInterceptor implements HandlerInterceptor {

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
        CreatorContext.clear();
        String uri = request.getRequestURI();
        if (uri == null) {
            return true;
        }
        // 小程序原生创作入口：成员登录态即作者本人
        if (uri.contains("/api/v1/creator/") && StpMemberUtil.isLogin()) {
            CreatorContext.set(StpMemberUtil.getLoginIdAsLong());
            return true;
        }
        if (uri.contains("/admin/") && StpAdminUtil.isCreator()) {
            CreatorContext.set(StpAdminUtil.creatorMemberId());
        }
        return true;
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response,
                                Object handler, Exception exception) {
        CreatorContext.clear();
    }
}
