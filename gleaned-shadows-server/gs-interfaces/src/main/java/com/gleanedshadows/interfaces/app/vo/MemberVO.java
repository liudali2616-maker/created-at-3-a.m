package com.gleanedshadows.interfaces.app.vo;

import com.gleanedshadows.application.identity.dto.MemberProfileDTO;

/**
 * 小程序端成员资料视图。id 由 JacksonConfig 统一序列化为字符串。
 */
public record MemberVO(Long id, String nickname, String avatarUrl) {

    public static MemberVO from(MemberProfileDTO member) {
        return new MemberVO(member.id(), member.nickname(), member.avatarUrl());
    }
}
