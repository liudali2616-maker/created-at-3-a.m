package com.gleanedshadows.application.identity;

import com.gleanedshadows.application.identity.dto.MemberProfileDTO;
import com.gleanedshadows.application.identity.port.WechatClient;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.domain.identity.repository.MemberRepository;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.Optional;

/**
 * 成员登录。通过 {@link WechatClient} 换取 openId：开发默认 mock，
 * 生产切换真实 jscode2session，登录逻辑保持一致。
 */
@Service
public class MemberAuthService {

    private final MemberRepository memberRepository;
    private final WechatClient wechatClient;

    public MemberAuthService(MemberRepository memberRepository, WechatClient wechatClient) {
        this.memberRepository = memberRepository;
        this.wechatClient = wechatClient;
    }

    @Transactional
    public MemberProfileDTO login(String code) {
        WechatClient.WechatSession session = wechatClient.code2Session(code);
        String openId = session.openId();
        LocalDateTime now = LocalDateTime.now();
        Optional<Member> existing = memberRepository.findByOpenId(openId);
        if (existing.isEmpty()) {
            try {
                return MemberProfileDTO.from(create(openId, session.unionId(), now));
            } catch (DuplicateKeyException ignored) {
                existing = memberRepository.findByOpenId(openId);
            }
        }
        Member member = existing.orElseThrow(
                () -> new BizException(ErrorCode.SYSTEM_ERROR, "登录异常，请重试", null));
        if (!member.isEnabled()) {
            throw new BizException(ErrorCode.FORBIDDEN, "账号已被禁用", null);
        }
        Member updated = new Member(member.id(), member.openId(), member.unionId(),
                member.nickname(), member.avatarUrl(), member.status(), now, member.createdAt());
        memberRepository.update(updated);
        return MemberProfileDTO.from(updated);
    }

    public MemberProfileDTO getById(Long id) {
        return memberRepository.findById(id)
                .map(MemberProfileDTO::from)
                .orElseThrow(() -> new BizException(ErrorCode.MEMBER_UNAUTHORIZED, "登录已失效", null));
    }

    private Member create(String openId, String unionId, LocalDateTime now) {
        long id = Ids.nextId();
        String suffix = String.valueOf(id);
        suffix = suffix.substring(suffix.length() - 4);
        Member member = new Member(id, openId, unionId, "夜读者" + suffix, "", 1, now, now);
        memberRepository.insert(member);
        return member;
    }
}
