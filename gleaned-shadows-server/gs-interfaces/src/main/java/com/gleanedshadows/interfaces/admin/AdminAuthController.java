package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.identity.AdminAuthService;
import com.gleanedshadows.application.identity.CreatorAuthService;
import com.gleanedshadows.application.identity.dto.AdminUserDTO;
import com.gleanedshadows.application.identity.dto.MemberProfileDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.AdminLoginRequest;
import com.gleanedshadows.interfaces.admin.request.CreatorLoginRequest;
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
 * 管理后台认证接口（账号密码登录、创作端票据登录、登出、获取当前登录身份）。
 */
@RestController
@RequestMapping("/admin/v1/auth")
public class AdminAuthController {

    private final AdminAuthService adminAuthService;
    private final CreatorAuthService creatorAuthService;

    public AdminAuthController(AdminAuthService adminAuthService, CreatorAuthService creatorAuthService) {
        this.adminAuthService = adminAuthService;
        this.creatorAuthService = creatorAuthService;
    }

    @PostMapping("/login")
    public Result<AdminLoginVO> login(@Valid @RequestBody AdminLoginRequest request) {
        AdminUserDTO admin = adminAuthService.authenticate(request.username(), request.password());
        StpAdminUtil.login(admin.id());
        return Result.ok(new AdminLoginVO(StpAdminUtil.getTokenValue(), AdminVO.from(admin)));
    }

    /**
     * 小程序创作入口：成员凭一次性票据换取创作身份。
     */
    @PostMapping("/creator-login")
    public Result<AdminLoginVO> creatorLogin(@Valid @RequestBody CreatorLoginRequest request) {
        MemberProfileDTO member = creatorAuthService.login(request.ticket());
        StpAdminUtil.loginAsCreator(member.id());
        AdminVO creator = new AdminVO(member.id(), "creator", member.nickname(), "CREATOR");
        return Result.ok(new AdminLoginVO(StpAdminUtil.getTokenValue(), creator));
    }

    @PostMapping("/logout")
    public Result<Void> logout() {
        StpAdminUtil.logout();
        return Result.ok();
    }

    @GetMapping("/me")
    public Result<AdminVO> me() {
        if (StpAdminUtil.isCreator()) {
            MemberProfileDTO member = creatorAuthService.profile(StpAdminUtil.creatorMemberId());
            return Result.ok(new AdminVO(member.id(), "creator", member.nickname(), "CREATOR"));
        }
        long adminId = StpAdminUtil.getLoginIdAsLong();
        return Result.ok(AdminVO.from(adminAuthService.getById(adminId)));
    }
}
