package com.gleanedshadows.application.identity;

import com.gleanedshadows.application.identity.dto.AdminUserDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.identity.model.AdminUser;
import com.gleanedshadows.domain.identity.repository.AdminUserRepository;
import org.springframework.stereotype.Service;

/**
 * 管理员认证应用服务。
 */
@Service
public class AdminAuthService {

    private final AdminUserRepository adminUserRepository;
    private final PasswordHasher passwordHasher;

    public AdminAuthService(AdminUserRepository adminUserRepository, PasswordHasher passwordHasher) {
        this.adminUserRepository = adminUserRepository;
        this.passwordHasher = passwordHasher;
    }

    public AdminUserDTO authenticate(String username, String rawPassword) {
        if (TextUtils.isBlank(username) || TextUtils.isBlank(rawPassword)) {
            throw new BizException(ErrorCode.ADMIN_UNAUTHORIZED, "账号或密码不正确", null);
        }
        AdminUser admin = adminUserRepository.findByUsername(username.trim())
                .orElseThrow(() -> new BizException(ErrorCode.ADMIN_UNAUTHORIZED, "账号或密码不正确", null));
        if (!admin.isEnabled()) {
            throw new BizException(ErrorCode.FORBIDDEN, "账号已禁用", null);
        }
        if (!passwordHasher.matches(rawPassword, admin.passwordHash())) {
            throw new BizException(ErrorCode.ADMIN_UNAUTHORIZED, "账号或密码不正确", null);
        }
        return AdminUserDTO.from(admin);
    }

    public AdminUserDTO getById(long id) {
        return adminUserRepository.findById(id)
                .map(AdminUserDTO::from)
                .orElseThrow(() -> new BizException(ErrorCode.ADMIN_UNAUTHORIZED, "管理员不存在", null));
    }
}
