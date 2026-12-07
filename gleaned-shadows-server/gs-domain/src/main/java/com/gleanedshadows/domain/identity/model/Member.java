package com.gleanedshadows.domain.identity.model;

import java.time.LocalDateTime;

public record Member(Long id, String openId, String unionId, String nickname, String avatarUrl,
                     int status, LocalDateTime lastLoginAt, LocalDateTime createdAt) {

    public boolean isEnabled() {
        return status == 1;
    }
}
