package com.gleanedshadows.domain.novel.repository;

import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;

import java.util.Collection;
import java.util.List;
import java.util.Map;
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

    /**
     * 按 ID 集合批量查询未删除小说，用于消除列表关联查询的 N+1 问题。
     */
    List<Novel> findByIds(Collection<Long> ids);

    Optional<Novel> findByTitle(String title);

    boolean existsByTitle(String title);

    List<Novel> findPage(NovelQuery query, long offset, long limit);

    long count(NovelQuery query);

    long countByStatus(NovelStatus status);

    long countByCategory(Long categoryId);

    /**
     * 按分类分组统计作品数；status 为 null 时统计全部状态，否则仅统计指定状态。
     */
    Map<Long, Long> countGroupByCategory(NovelStatus status);

    long sumChapterCount();

    long sumViewCount();

    List<Novel> findHot(int limit);

    /**
     * 原子递增阅读量。
     */
    void incrementViewCount(Long novelId);

    /**
     * 批量回写阅读量增量（Redis 缓冲落库用）。
     */
    void addViewCount(Long novelId, long delta);

    /**
     * 原子调整书架收藏数（delta 可为正或负，最小不低于 0）。
     */
    void adjustBookshelfCount(Long novelId, int delta);

    void deleteById(Long id);
}
