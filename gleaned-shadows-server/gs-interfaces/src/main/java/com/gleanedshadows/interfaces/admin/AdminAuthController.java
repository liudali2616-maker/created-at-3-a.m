package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.identity.AdminAuthService;
import com.gleanedshadows.application.identity.dto.AdminUserDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.AdminLoginRequest;
import com.gleanedshadows.interfaces.admin.vo.AdminLoginVO;
import com.gleanedshadows.interfaces.admin.vo.AdminVO;
import com.gleanedshadows.interfaces.config.StpAdminUtil;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 管理后台认证接口（账号密码登录、登出、获取当前管理员信息）。
 */
@RestController
@RequestMapping("/admin/v1/auth")
public class AdminAuthController {

    private final AdminAuthService adminAuthService;

    public AdminAuthController(AdminAuthService adminAuthService) {
        this.adminAuthService = adminAuthService;
    }

    @PostMapping("/login")
    public Result<AdminLoginVO> login(@Valid @RequestBody AdminLoginRequest request) {
        AdminUserDTO admin = adminAuthService.authenticate(request.username(), request.password());
        StpAdminUtil.login(admin.id());
        return Result.ok(new AdminLoginVO(StpAdminUtil.getTokenValue(), AdminVO.from(admin)));
    }

    @PostMapping("/logout")
    public Result<Void> logout() {
        StpAdminUtil.logout();
        return Result.ok();
    }

    @GetMapping("/me")
    public Result<AdminVO> me() {
        long adminId = StpAdminUtil.getLoginIdAsLong();
        return Result.ok(AdminVO.from(adminAuthService.getById(adminId)));
    }
}
