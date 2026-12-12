package com.gleanedshadows.application.identity.dto;

import com.gleanedshadows.domain.identity.model.Member;

/**
 * 成员个人资料 DTO，隔离领域模型与接口层（不包含 openId/unionId 等敏感字段）。
 */
public record MemberProfileDTO(Long id, String nickname, String avatarUrl) {

    public static MemberProfileDTO from(Member member) {
        return new MemberProfileDTO(member.id(), member.nickname(), member.avatarUrl());
    }
}
