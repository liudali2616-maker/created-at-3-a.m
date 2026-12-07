package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.identity.MemberQueryService;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/admin/v1/members")
public class AdminMemberController {

    private final MemberQueryService memberQueryService;

    public AdminMemberController(MemberQueryService memberQueryService) {
        this.memberQueryService = memberQueryService;
    }

    @GetMapping
    public Result<PageResult<MemberQueryService.MemberDTO>> page(
            @RequestParam(defaultValue = "1") long page,
            @RequestParam(defaultValue = "10") long size,
            @RequestParam(required = false) String keyword) {
        return Result.ok(memberQueryService.page(page, size, keyword));
    }
}
