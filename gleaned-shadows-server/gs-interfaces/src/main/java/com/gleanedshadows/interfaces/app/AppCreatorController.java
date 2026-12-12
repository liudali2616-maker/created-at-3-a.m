package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.identity.CreatorAuthService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.app.vo.CreatorTicketVO;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 小程序创作入口：已登录成员换取一次性票据，用于免密进入管理端创作。
 */
@RestController
@RequestMapping("/api/v1/creator")
public class AppCreatorController {

    private final CreatorAuthService creatorAuthService;

    public AppCreatorController(CreatorAuthService creatorAuthService) {
        this.creatorAuthService = creatorAuthService;
    }

    @PostMapping("/ticket")
    public Result<CreatorTicketVO> ticket() {
        long memberId = StpMemberUtil.getLoginIdAsLong();
        return Result.ok(new CreatorTicketVO(creatorAuthService.issueTicket(memberId)));
    }
}
