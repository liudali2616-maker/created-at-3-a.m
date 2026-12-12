package com.gleanedshadows.interfaces.admin.vo;

import com.gleanedshadows.application.identity.dto.AdminUserDTO;

/**
 * 管理端当前登录管理员视图。id 由 JacksonConfig 统一序列化为字符串。
 */
public record AdminVO(Long id, String username, String nickname, String role) {

    public static AdminVO from(AdminUserDTO admin) {
        return new AdminVO(admin.id(), admin.username(), admin.nickname(), admin.role());
    }
}
