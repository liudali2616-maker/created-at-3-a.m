package com.gleanedshadows.application.identity;

import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.domain.identity.repository.MemberRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class MemberQueryService {

    private final MemberRepository memberRepository;

    public MemberQueryService(MemberRepository memberRepository) {
        this.memberRepository = memberRepository;
    }

    public PageResult<MemberDTO> page(long page, long size, String keyword) {
        long safePage = Math.max(1, page);
        long safeSize = Math.min(100, Math.max(1, size));
        String safeKeyword = TextUtils.isBlank(keyword) ? null : keyword.trim();
        long total = memberRepository.count(safeKeyword);
        List<MemberDTO> records = total == 0
                ? List.of()
                : memberRepository.findPage(safeKeyword, (safePage - 1) * safeSize, safeSize)
                        .stream().map(this::toDTO).toList();
        return PageResult.of(safePage, safeSize, total, records);
    }

    private MemberDTO toDTO(Member member) {
        return new MemberDTO(member.id(), member.nickname(), member.avatarUrl(), member.status(),
                member.lastLoginAt(), member.createdAt());
    }

    public record MemberDTO(Long id, String nickname, String avatarUrl, int status,
                            LocalDateTime lastLoginAt, LocalDateTime createdAt) {
    }
}
