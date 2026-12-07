package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.identity.model.Member;
import com.gleanedshadows.domain.identity.repository.MemberRepository;
import com.gleanedshadows.infrastructure.persistence.converter.MemberConverter;
import com.gleanedshadows.infrastructure.persistence.entity.MemberDO;
import com.gleanedshadows.infrastructure.persistence.mapper.MemberMapper;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public class MemberRepositoryImpl implements MemberRepository {

    private final MemberMapper memberMapper;

    public MemberRepositoryImpl(MemberMapper memberMapper) {
        this.memberMapper = memberMapper;
    }

    @Override
    public Optional<Member> findById(Long id) {
        return Optional.ofNullable(memberMapper.selectById(id)).map(MemberConverter::toDomain);
    }

    @Override
    public Optional<Member> findByOpenId(String openId) {
        return Optional.ofNullable(memberMapper.selectOne(Wrappers.<MemberDO>lambdaQuery()
                        .eq(MemberDO::getOpenId, openId)))
                .map(MemberConverter::toDomain);
    }

    @Override
    public List<Member> findPage(String keyword, long offset, long limit) {
        LambdaQueryWrapper<MemberDO> wrapper = buildQuery(keyword);
        wrapper.orderByDesc(MemberDO::getCreatedAt)
                .last("LIMIT " + Math.max(1, limit) + " OFFSET " + Math.max(0, offset));
        return memberMapper.selectList(wrapper).stream().map(MemberConverter::toDomain).toList();
    }

    @Override
    public long count(String keyword) {
        return memberMapper.selectCount(buildQuery(keyword));
    }

    @Override
    public void insert(Member member) {
        memberMapper.insert(MemberConverter.toDO(member));
    }

    @Override
    public void update(Member member) {
        memberMapper.updateById(MemberConverter.toDO(member));
    }

    private LambdaQueryWrapper<MemberDO> buildQuery(String keyword) {
        LambdaQueryWrapper<MemberDO> wrapper = Wrappers.<MemberDO>lambdaQuery();
        if (TextUtils.isNotBlank(keyword)) {
            wrapper.and(inner -> inner.like(MemberDO::getNickname, keyword)
                    .or().like(MemberDO::getOpenId, keyword));
        }
        return wrapper;
    }
}
