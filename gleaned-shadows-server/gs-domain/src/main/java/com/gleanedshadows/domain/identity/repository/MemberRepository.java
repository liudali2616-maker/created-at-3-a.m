package com.gleanedshadows.domain.identity.repository;

import com.gleanedshadows.domain.identity.model.Member;

import java.util.List;
import java.util.Optional;

public interface MemberRepository {

    Optional<Member> findById(Long id);

    Optional<Member> findByOpenId(String openId);

    List<Member> findPage(String keyword, long offset, long limit);

    long count(String keyword);

    void insert(Member member);

    void update(Member member);
}
