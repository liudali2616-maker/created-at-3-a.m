package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.identity.MemberAuthService;
import com.gleanedshadows.application.identity.dto.MemberProfileDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.app.request.WechatLoginRequest;
import com.gleanedshadows.interfaces.app.vo.LoginVO;
import com.gleanedshadows.interfaces.app.vo.MemberVO;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 小程序成员认证接口（微信登录、登出、个人资料）。
 */
@RestController
@RequestMapping("/api/v1/auth")
public class AppAuthController {

    private final MemberAuthService memberAuthService;

    public AppAuthController(MemberAuthService memberAuthService) {
        this.memberAuthService = memberAuthService;
    }

    @PostMapping("/wechat/login")
    public Result<LoginVO> login(@Valid @RequestBody WechatLoginRequest request) {
        MemberProfileDTO member = memberAuthService.login(request.code());
        StpMemberUtil.login(member.id());
        return Result.ok(new LoginVO(StpMemberUtil.getTokenValue(), MemberVO.from(member)));
    }

    @PostMapping("/logout")
    public Result<Void> logout() {
        StpMemberUtil.logout();
        return Result.ok();
    }

    @GetMapping("/me")
    public Result<MemberVO> me() {
        long memberId = StpMemberUtil.getLoginIdAsLong();
        return Result.ok(MemberVO.from(memberAuthService.getById(memberId)));
    }
}
