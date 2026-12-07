package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.bookshelf.model.BookshelfEntry;
import com.gleanedshadows.domain.bookshelf.repository.BookshelfRepository;
import com.gleanedshadows.infrastructure.persistence.entity.BookshelfDO;
import com.gleanedshadows.infrastructure.persistence.mapper.BookshelfMapper;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public class BookshelfRepositoryImpl implements BookshelfRepository {

    private final BookshelfMapper bookshelfMapper;

    public BookshelfRepositoryImpl(BookshelfMapper bookshelfMapper) {
        this.bookshelfMapper = bookshelfMapper;
    }

    @Override
    public List<BookshelfEntry> findByMemberId(Long memberId) {
        return bookshelfMapper.selectList(Wrappers.<BookshelfDO>lambdaQuery()
                        .eq(BookshelfDO::getMemberId, memberId)
                        .orderByDesc(BookshelfDO::getUpdatedAt))
                .stream().map(this::toDomain).toList();
    }

    @Override
    public Optional<BookshelfEntry> findByMemberAndNovel(Long memberId, Long novelId) {
        return Optional.ofNullable(bookshelfMapper.selectOne(Wrappers.<BookshelfDO>lambdaQuery()
                        .eq(BookshelfDO::getMemberId, memberId)
                        .eq(BookshelfDO::getNovelId, novelId)))
                .map(this::toDomain);
    }

    @Override
    public void insert(BookshelfEntry entry) {
        BookshelfDO data = new BookshelfDO();
        data.setId(entry.id());
        data.setMemberId(entry.memberId());
        data.setNovelId(entry.novelId());
        data.setCreatedAt(entry.createdAt());
        data.setUpdatedAt(entry.updatedAt());
        bookshelfMapper.insert(data);
    }

    @Override
    public void delete(Long memberId, Long novelId) {
        bookshelfMapper.delete(Wrappers.<BookshelfDO>lambdaQuery()
                .eq(BookshelfDO::getMemberId, memberId)
                .eq(BookshelfDO::getNovelId, novelId));
    }

    private BookshelfEntry toDomain(BookshelfDO data) {
        return new BookshelfEntry(data.getId(), data.getMemberId(), data.getNovelId(),
                data.getCreatedAt(), data.getUpdatedAt());
    }
}
