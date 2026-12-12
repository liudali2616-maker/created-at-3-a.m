package com.gleanedshadows.application.identity.dto;

import com.gleanedshadows.domain.identity.model.AdminUser;

/**
 * 管理员基本信息 DTO，隔离领域模型与接口层。
 */
public record AdminUserDTO(Long id, String username, String nickname, String role) {

    public static AdminUserDTO from(AdminUser admin) {
        return new AdminUserDTO(admin.id(), admin.username(), admin.nickname(), admin.role());
    }
}
