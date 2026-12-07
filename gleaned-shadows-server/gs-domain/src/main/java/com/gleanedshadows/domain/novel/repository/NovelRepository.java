package com.gleanedshadows.domain.novel.repository;

import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;

import java.util.List;
import java.util.Optional;

/**
 * 小说聚合仓储端口。实现位于基础设施层，领域层不感知 ORM。
 */
public interface NovelRepository {

    void insert(Novel novel);

    /**
     * 按版本号乐观锁更新，返回 false 表示版本冲突。
     */
    boolean update(Novel novel);

    Optional<Novel> findById(Long id);

    Optional<Novel> findByTitle(String title);

    boolean existsByTitle(String title);

    List<Novel> findPage(NovelQuery query, long offset, long limit);

    long count(NovelQuery query);

    long countByStatus(NovelStatus status);

    long countByCategory(Long categoryId);

    long sumChapterCount();

    long sumViewCount();

    List<Novel> findHot(int limit);

    void deleteById(Long id);
}
