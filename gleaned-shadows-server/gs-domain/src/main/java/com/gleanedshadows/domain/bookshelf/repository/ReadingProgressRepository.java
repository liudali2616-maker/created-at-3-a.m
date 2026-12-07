package com.gleanedshadows.domain.bookshelf.repository;

import com.gleanedshadows.domain.bookshelf.model.ReadingProgress;

import java.util.List;
import java.util.Optional;

public interface ReadingProgressRepository {

    Optional<ReadingProgress> findByMemberAndNovel(Long memberId, Long novelId);

    List<ReadingProgress> findByMemberId(Long memberId);

    void save(ReadingProgress progress);
}
