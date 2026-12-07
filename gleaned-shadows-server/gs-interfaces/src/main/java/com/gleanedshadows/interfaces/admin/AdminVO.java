package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.domain.identity.model.AdminUser;

public record AdminVO(String id, String username, String nickname, String role) {

    public static AdminVO from(AdminUser admin) {
        return new AdminVO(
                String.valueOf(admin.id()),
                admin.username(),
                admin.nickname(),
                admin.role());
    }
}
