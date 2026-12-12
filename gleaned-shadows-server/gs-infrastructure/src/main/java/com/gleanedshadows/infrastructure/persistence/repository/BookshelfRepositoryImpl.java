package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.bookshelf.model.BookshelfEntry;
import com.gleanedshadows.domain.bookshelf.repository.BookshelfRepository;
import com.gleanedshadows.infrastructure.persistence.entity.BookshelfDO;
import com.gleanedshadows.infrastructure.persistence.mapper.BookshelfMapper;
import org.springframework.dao.DuplicateKeyException;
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
    public boolean insert(BookshelfEntry entry) {
        BookshelfDO data = new BookshelfDO();
        data.setId(entry.id());
        data.setMemberId(entry.memberId());
        data.setNovelId(entry.novelId());
        data.setCreatedAt(entry.createdAt());
        data.setUpdatedAt(entry.updatedAt());
        try {
            return bookshelfMapper.insert(data) > 0;
        } catch (DuplicateKeyException ignored) {
            return false;
        }
    }

    @Override
    public boolean delete(Long memberId, Long novelId) {
        return bookshelfMapper.delete(Wrappers.<BookshelfDO>lambdaQuery()
                .eq(BookshelfDO::getMemberId, memberId)
                .eq(BookshelfDO::getNovelId, novelId)) > 0;
    }

    private BookshelfEntry toDomain(BookshelfDO data) {
        return new BookshelfEntry(data.getId(), data.getMemberId(), data.getNovelId(),
                data.getCreatedAt(), data.getUpdatedAt());
    }
}
