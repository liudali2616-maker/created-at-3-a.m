package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.identity.MemberAuthService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/auth")
public class AppAuthController {

    private final MemberAuthService memberAuthService;

    public AppAuthController(MemberAuthService memberAuthService) {
        this.memberAuthService = memberAuthService;
    }

    @PostMapping("/wechat/login")
    public Result<LoginVO> login(@RequestBody WechatLoginRequest request) {
        Member member = memberAuthService.login(request == null ? null : request.code());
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

    public record WechatLoginRequest(String code) {
    }

    public record LoginVO(String token, MemberVO member) {
    }

    public record MemberVO(String id, String nickname, String avatarUrl) {

        public static MemberVO from(Member member) {
            return new MemberVO(String.valueOf(member.id()), member.nickname(), member.avatarUrl());
        }
    }
}
