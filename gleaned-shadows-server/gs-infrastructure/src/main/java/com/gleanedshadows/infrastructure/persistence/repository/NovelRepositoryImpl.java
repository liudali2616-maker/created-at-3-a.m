package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.common.context.CreatorContext;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import com.gleanedshadows.infrastructure.persistence.converter.NovelConverter;
import com.gleanedshadows.infrastructure.persistence.entity.NovelDO;
import com.gleanedshadows.infrastructure.persistence.mapper.NovelMapper;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

@Repository
public class NovelRepositoryImpl implements NovelRepository {

    private static final String VIEW_KEY_PREFIX = "gs:view:novel:";
    private static final String VIEW_PENDING_KEY = "gs:view:pending";

    private final NovelMapper novelMapper;
    private final StringRedisTemplate redisTemplate;

    public NovelRepositoryImpl(NovelMapper novelMapper, StringRedisTemplate redisTemplate) {
        this.novelMapper = novelMapper;
        this.redisTemplate = redisTemplate;
    }

    @Override
    public void insert(Novel novel) {
        novelMapper.insert(NovelConverter.toDO(novel));
    }

    @Override
    public boolean update(Novel novel) {
        int rows = novelMapper.update(null, Wrappers.<NovelDO>lambdaUpdate()
                .eq(NovelDO::getId, novel.id())
                .eq(NovelDO::getVersion, novel.version())
                .eq(NovelDO::getDeleted, 0)
                .set(NovelDO::getTitle, novel.title())
                .set(NovelDO::getAuthorName, novel.authorName())
                .set(NovelDO::getCoverUrl, novel.coverUrl())
                .set(NovelDO::getSummary, novel.summary())
                .set(NovelDO::getCategoryId, novel.categoryId())
                .set(NovelDO::getTags, NovelConverter.toDO(novel).getTags())
                .set(NovelDO::getStatus, novel.status().name())
                .set(NovelDO::getWordCount, novel.wordCount())
                .set(NovelDO::getChapterCount, novel.chapterCount())
                .set(NovelDO::getViewCount, novel.viewCount())
                .set(NovelDO::getBookshelfCount, novel.bookshelfCount())
                .set(NovelDO::getLatestChapterId, novel.latestChapterId())
                .set(NovelDO::getLatestChapterSeq, novel.latestChapterSeq())
                .set(NovelDO::getLatestChapterTitle, novel.latestChapterTitle())
                .set(NovelDO::getPublishedAt, novel.publishedAt())
                .set(NovelDO::getUpdatedAt, novel.updatedAt())
                .set(NovelDO::getVersion, novel.version() + 1));
        return rows > 0;
    }

    @Override
    public Optional<Novel> findById(Long id) {
        LambdaQueryWrapper<NovelDO> wrapper = Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getId, id)
                .eq(NovelDO::getDeleted, 0);
        Long creator = CreatorContext.current();
        if (creator != null) {
            wrapper.eq(NovelDO::getAuthorMemberId, creator);
        }
        NovelDO record = novelMapper.selectOne(wrapper);
        return Optional.ofNullable(record).map(NovelConverter::toDomain);
    }

    @Override
    public List<Novel> findByIds(Collection<Long> ids) {
        if (ids == null || ids.isEmpty()) {
            return List.of();
        }
        return novelMapper.selectList(Wrappers.<NovelDO>lambdaQuery()
                        .in(NovelDO::getId, ids)
                        .eq(NovelDO::getDeleted, 0))
                .stream()
                .map(NovelConverter::toDomain)
                .toList();
    }

    @Override
    public Optional<Novel> findByTitle(String title) {
        List<NovelDO> records = novelMapper.selectList(Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getTitle, title)
                .eq(NovelDO::getDeleted, 0)
                .last("LIMIT 1"));
        return records.stream().findFirst().map(NovelConverter::toDomain);
    }

    @Override
    public boolean existsByTitle(String title) {
        return novelMapper.selectCount(Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getTitle, title)
                .eq(NovelDO::getDeleted, 0)) > 0;
    }

    @Override
    public List<Novel> findPage(NovelQuery query, long offset, long limit) {
        LambdaQueryWrapper<NovelDO> wrapper = buildQuery(query);
        if (query != null && query.hot()) {
            wrapper.orderByDesc(NovelDO::getViewCount).orderByDesc(NovelDO::getUpdatedAt);
        } else {
            wrapper.orderByDesc(NovelDO::getUpdatedAt);
        }
        wrapper.last("LIMIT " + Math.max(1, limit) + " OFFSET " + Math.max(0, offset));
        return novelMapper.selectList(wrapper).stream()
                .map(NovelConverter::toDomain)
                .toList();
    }

    @Override
    public long count(NovelQuery query) {
        return novelMapper.selectCount(buildQuery(query));
    }

    @Override
    public long countByStatus(NovelStatus status) {
        return novelMapper.selectCount(Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getStatus, status.name())
                .eq(NovelDO::getDeleted, 0));
    }

    @Override
    public long countByCategory(Long categoryId) {
        return novelMapper.selectCount(Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getCategoryId, categoryId)
                .eq(NovelDO::getDeleted, 0));
    }

    @Override
    public Map<Long, Long> countGroupByCategory(NovelStatus status) {
        QueryWrapper<NovelDO> wrapper = new QueryWrapper<NovelDO>()
                .select("category_id AS categoryId", "COUNT(*) AS total")
                .eq("deleted", 0)
                .groupBy("category_id");
        if (status != null) {
            wrapper.eq("status", status.name());
        }
        List<Map<String, Object>> rows = novelMapper.selectMaps(wrapper);
        Map<Long, Long> result = new HashMap<>();
        for (Map<String, Object> row : rows) {
            Object catVal = row.get("categoryId") != null ? row.get("categoryId") : row.get("CATEGORYID");
            Object totalVal = row.get("total") != null ? row.get("total") : row.get("TOTAL");
            if (catVal != null && totalVal != null) {
                long catId = catVal instanceof Number n ? n.longValue() : Long.parseLong(catVal.toString());
                long cnt = totalVal instanceof Number n ? n.longValue() : Long.parseLong(totalVal.toString());
                result.put(catId, cnt);
            }
        }
        return result;
    }

    @Override
    public long sumChapterCount() {
        return sum("COALESCE(SUM(chapter_count),0)");
    }

    @Override
    public long sumViewCount() {
        return sum("COALESCE(SUM(view_count),0)");
    }

    @Override
    public List<Novel> findHot(int limit) {
        return novelMapper.selectList(Wrappers.<NovelDO>lambdaQuery()
                        .eq(NovelDO::getDeleted, 0)
                        .eq(NovelDO::getStatus, NovelStatus.PUBLISHED.name())
                        .orderByDesc(NovelDO::getViewCount)
                        .last("LIMIT " + Math.max(1, limit)))
                .stream()
                .map(NovelConverter::toDomain)
                .toList();
    }

    @Override
    public void incrementViewCount(Long novelId) {
        try {
            redisTemplate.opsForValue().increment(VIEW_KEY_PREFIX + novelId);
            redisTemplate.opsForSet().add(VIEW_PENDING_KEY, String.valueOf(novelId));
            return;
        } catch (Exception ignored) {
            // Redis 不可用时退化为直接写库，保证阅读量不丢
        }
        addViewCount(novelId, 1L);
    }

    @Override
    public void addViewCount(Long novelId, long delta) {
        if (novelId == null || delta <= 0) {
            return;
        }
        novelMapper.update(null, Wrappers.<NovelDO>lambdaUpdate()
                .eq(NovelDO::getId, novelId)
                .eq(NovelDO::getDeleted, 0)
                .setSql("view_count = view_count + " + delta));
    }

    /**
     * 每 30 秒把 Redis 里的阅读量增量批量回写数据库。
     * 用 GETDEL 取增量，两个实例同时刷也不会重复累加。
     */
    @Scheduled(fixedDelay = 30000L, initialDelay = 15000L)
    public void flushViewCounts() {
        Set<String> pending;
        try {
            pending = redisTemplate.opsForSet().members(VIEW_PENDING_KEY);
        } catch (Exception ignored) {
            return;
        }
        if (pending == null || pending.isEmpty()) {
            return;
        }
        for (String novelId : pending) {
            try {
                String buffered = redisTemplate.opsForValue().getAndDelete(VIEW_KEY_PREFIX + novelId);
                if (buffered != null) {
                    long delta = Long.parseLong(buffered);
                    if (delta > 0) {
                        addViewCount(Long.valueOf(novelId), delta);
                    }
                }
                redisTemplate.opsForSet().remove(VIEW_PENDING_KEY, novelId);
            } catch (Exception ignored) {
                // 单个作品回写失败时保留待下次重试
            }
        }
    }

    @Override
    public void adjustBookshelfCount(Long novelId, int delta) {
        if (delta == 0) {
            return;
        }
        String expr = delta > 0
                ? "bookshelf_count = bookshelf_count + " + delta
                : "bookshelf_count = CASE WHEN bookshelf_count > " + (-delta) + " THEN bookshelf_count - " + (-delta) + " ELSE 0 END";
        novelMapper.update(null, Wrappers.<NovelDO>lambdaUpdate()
                .eq(NovelDO::getId, novelId)
                .eq(NovelDO::getDeleted, 0)
                .setSql(expr));
    }

    @Override
    public void deleteById(Long id) {
        novelMapper.update(null, Wrappers.<NovelDO>lambdaUpdate()
                .eq(NovelDO::getId, id)
                .eq(NovelDO::getDeleted, 0)
                .set(NovelDO::getDeleted, 1)
                .set(NovelDO::getUpdatedAt, LocalDateTime.now()));
    }

    private LambdaQueryWrapper<NovelDO> buildQuery(NovelQuery query) {
        LambdaQueryWrapper<NovelDO> wrapper = Wrappers.<NovelDO>lambdaQuery()
                .eq(NovelDO::getDeleted, 0);
        Long creator = CreatorContext.current();
        if (creator != null) {
            wrapper.eq(NovelDO::getAuthorMemberId, creator);
        }
        if (query == null) {
            return wrapper;
        }
        if (query.status() != null) {
            wrapper.eq(NovelDO::getStatus, query.status().name());
        }
        if (query.categoryId() != null) {
            wrapper.eq(NovelDO::getCategoryId, query.categoryId());
        }
        if (TextUtils.isNotBlank(query.keyword())) {
            String keyword = query.keyword();
            wrapper.and(inner -> inner.like(NovelDO::getTitle, keyword)
                    .or().like(NovelDO::getAuthorName, keyword)
                    .or().like(NovelDO::getSummary, keyword));
        }
        return wrapper;
    }

    private long sum(String expression) {
        List<Map<String, Object>> rows = novelMapper.selectMaps(
                new QueryWrapper<NovelDO>().select(expression + " AS total").eq("deleted", 0));
        if (rows.isEmpty() || rows.get(0).isEmpty()) {
            return 0L;
        }
        Object value = rows.get(0).values().iterator().next();
        if (value == null) {
            return 0L;
        }
        return value instanceof Number number ? number.longValue()
                : Long.parseLong(value.toString());
    }
}
