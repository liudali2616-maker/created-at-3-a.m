package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.identity.model.AdminUser;
import com.gleanedshadows.domain.identity.repository.AdminUserRepository;
import com.gleanedshadows.infrastructure.persistence.entity.AdminUserDO;
import com.gleanedshadows.infrastructure.persistence.mapper.AdminUserMapper;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public class AdminUserRepositoryImpl implements AdminUserRepository {

    private final AdminUserMapper adminUserMapper;

    public AdminUserRepositoryImpl(AdminUserMapper adminUserMapper) {
        this.adminUserMapper = adminUserMapper;
    }

    @Override
    public Optional<AdminUser> findByUsername(String username) {
        AdminUserDO record = adminUserMapper.selectOne(
                Wrappers.<AdminUserDO>lambdaQuery().eq(AdminUserDO::getUsername, username));
        return Optional.ofNullable(record).map(this::toDomain);
    }

    @Override
    public Optional<AdminUser> findById(Long id) {
        return Optional.ofNullable(adminUserMapper.selectById(id)).map(this::toDomain);
    }

    private AdminUser toDomain(AdminUserDO record) {
        return new AdminUser(
                record.getId(),
                record.getUsername(),
                record.getPasswordHash(),
                record.getNickname(),
                record.getRole(),
                record.getStatus() == null ? 0 : record.getStatus());
    }
}
