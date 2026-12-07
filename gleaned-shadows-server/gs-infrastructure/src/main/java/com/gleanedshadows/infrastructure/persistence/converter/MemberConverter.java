package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.infrastructure.persistence.entity.MemberDO;

public final class MemberConverter {

    private MemberConverter() {
    }

    public static Member toDomain(MemberDO record) {
        return new Member(record.getId(), record.getOpenId(), record.getUnionId(),
                record.getNickname(), record.getAvatarUrl(),
                record.getStatus() == null ? 0 : record.getStatus(),
                record.getLastLoginAt(), record.getCreatedAt());
    }

    public static MemberDO toDO(Member member) {
        MemberDO record = new MemberDO();
        record.setId(member.id());
        record.setOpenId(member.openId());
        record.setUnionId(member.unionId());
        record.setNickname(member.nickname());
        record.setAvatarUrl(member.avatarUrl());
        record.setStatus(member.status());
        record.setLastLoginAt(member.lastLoginAt());
        record.setCreatedAt(member.createdAt());
        return record;
    }
}
