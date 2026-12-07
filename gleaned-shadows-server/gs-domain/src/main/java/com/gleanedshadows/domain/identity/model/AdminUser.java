package com.gleanedshadows.domain.identity.model;

public record AdminUser(
        Long id,
        String username,
        String passwordHash,
        String nickname,
        String role,
        int status
) {

    public boolean isEnabled() {
        return status == 1;
    }
}
