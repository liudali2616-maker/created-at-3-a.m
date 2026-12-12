package com.gleanedshadows.application.identity;

import com.gleanedshadows.application.identity.dto.MemberProfileDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.domain.identity.repository.MemberRepository;
import org.springframework.stereotype.Service;

/**
 * 创作端身份桥接：小程序成员换取一次性票据，管理端凭票据换取创作身份。
 */
@Service
public class CreatorAuthService {

    private final CreatorTicketStore ticketStore;
    private final MemberRepository memberRepository;

    public CreatorAuthService(CreatorTicketStore ticketStore, MemberRepository memberRepository) {
        this.ticketStore = ticketStore;
        this.memberRepository = memberRepository;
    }

    public String issueTicket(long memberId) {
        requireEnabled(memberId);
        return ticketStore.issue(memberId);
    }

    public MemberProfileDTO login(String ticket) {
        long memberId = ticketStore.consume(ticket)
                .orElseThrow(() -> new BizException(ErrorCode.FORBIDDEN,
                        "创作入口已失效，请从「我的」重新进入", null));
        return MemberProfileDTO.from(requireEnabled(memberId));
    }

    public MemberProfileDTO profile(long memberId) {
        return MemberProfileDTO.from(requireEnabled(memberId));
    }

    private Member requireEnabled(long memberId) {
        Member member = memberRepository.findById(memberId)
                .orElseThrow(() -> new BizException(ErrorCode.MEMBER_UNAUTHORIZED,
                        "登录已失效，请重新登录", null));
        if (!member.isEnabled()) {
            throw new BizException(ErrorCode.FORBIDDEN, "账号已被禁用", null);
        }
        return member;
    }
}
