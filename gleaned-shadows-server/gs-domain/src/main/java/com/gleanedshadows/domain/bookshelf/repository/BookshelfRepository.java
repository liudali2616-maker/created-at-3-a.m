package com.gleanedshadows.domain.bookshelf.repository;

import com.gleanedshadows.domain.bookshelf.model.BookshelfEntry;

import java.util.List;
import java.util.Optional;

public interface BookshelfRepository {

    List<BookshelfEntry> findByMemberId(Long memberId);

    Optional<BookshelfEntry> findByMemberAndNovel(Long memberId, Long novelId);

    void insert(BookshelfEntry entry);

    void delete(Long memberId, Long novelId);
}
