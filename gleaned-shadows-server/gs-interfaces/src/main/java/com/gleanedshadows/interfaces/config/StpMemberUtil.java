package com.gleanedshadows.interfaces.config;

import cn.dev33.satoken.stp.StpLogic;

public final class StpMemberUtil {

    public static final String TYPE = "member";
    public static final StpLogic LOGIC = new StpLogic(TYPE);

    private StpMemberUtil() {
    }

    public static void login(Object id) {
        LOGIC.login(id);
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

    public static long getLoginIdAsLong() {
        return LOGIC.getLoginIdAsLong();
    }

    public static String getTokenValue() {
        return LOGIC.getTokenValue();
    }
}
