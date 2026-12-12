package com.gleanedshadows.interfaces.config;

import cn.dev33.satoken.stp.StpLogic;

public final class StpAdminUtil {

    public static final String TYPE = "admin";
    public static final StpLogic LOGIC = new StpLogic(TYPE);

    /**
     * 创作端登录标识前缀：与管理员数字 ID 区分，避免与 gs_admin_user 主键冲突。
     */
    private static final String CREATOR_PREFIX = "creator:";

    private StpAdminUtil() {
    }

    public static void login(Object id) {
        LOGIC.login(id);
    }

    /**
     * 以小程序成员身份进入管理端创作，共享 admin 会话空间但标识带前缀。
     */
    public static void loginAsCreator(long memberId) {
        LOGIC.login(CREATOR_PREFIX + memberId);
    }

    public static void logout() {
        LOGIC.logout();
    }

    public static boolean isLogin() {
        return LOGIC.isLogin();
    }

    public static void checkLogin() {
        LOGIC.checkLogin();
    }

    public static boolean isCreator() {
        return LOGIC.isLogin() && LOGIC.getLoginIdAsString().startsWith(CREATOR_PREFIX);
    }

    public static long creatorMemberId() {
        return Long.parseLong(LOGIC.getLoginIdAsString().substring(CREATOR_PREFIX.length()));
    }

    /**
     * 当前操作者 ID：管理员返回管理员 ID，创作者返回成员 ID，用于审计字段。
     */
    public static long operatorId() {
        return isCreator() ? creatorMemberId() : getLoginIdAsLong();
    }

    public static long getLoginIdAsLong() {
        return LOGIC.getLoginIdAsLong();
    }

    public static String getTokenValue() {
        return LOGIC.getTokenValue();
    }
}
