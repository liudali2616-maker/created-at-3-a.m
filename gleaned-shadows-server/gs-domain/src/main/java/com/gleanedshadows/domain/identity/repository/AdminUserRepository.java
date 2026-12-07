package com.gleanedshadows.domain.identity.repository;

import com.gleanedshadows.domain.identity.model.AdminUser;

import java.util.Optional;

public interface AdminUserRepository {

    Optional<AdminUser> findByUsername(String username);

    Optional<AdminUser> findById(Long id);
}
