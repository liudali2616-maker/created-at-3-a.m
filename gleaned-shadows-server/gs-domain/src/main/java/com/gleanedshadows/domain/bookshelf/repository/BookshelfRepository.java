package com.gleanedshadows.domain.bookshelf.repository;

import com.gleanedshadows.domain.bookshelf.model.BookshelfEntry;

import java.util.List;
import java.util.Optional;

public interface BookshelfRepository {

    List<BookshelfEntry> findByMemberId(Long memberId);

    Optional<BookshelfEntry> findByMemberAndNovel(Long memberId, Long novelId);

    /**
     * 幂等插入书架记录；已存在（含并发唯一键冲突）时返回 false。
     */
    boolean insert(BookshelfEntry entry);

    /**
     * 移除书架记录；实际删除了行时返回 true。
     */
    boolean delete(Long memberId, Long novelId);
}
