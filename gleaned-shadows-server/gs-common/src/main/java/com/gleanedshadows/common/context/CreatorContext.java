package com.gleanedshadows.common.context;

/**
 * 创作端作者上下文：非空表示本次请求来自小程序创作入口，仅能访问本人作品。
 * 由 Web 层拦截器写入并在请求结束时清理，领域/基础设施层只读取。
 */
public final class CreatorContext {

    private static final ThreadLocal<Long> CURRENT = new ThreadLocal<>();

    private CreatorContext() {
    }

    public static Long current() {
        return CURRENT.get();
    }

    public static void set(Long memberId) {
        CURRENT.set(memberId);
    }

    public static void clear() {
        CURRENT.remove();
    }
}
