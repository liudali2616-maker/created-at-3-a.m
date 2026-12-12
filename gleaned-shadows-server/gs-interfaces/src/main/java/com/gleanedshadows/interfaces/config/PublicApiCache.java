package com.gleanedshadows.interfaces.config;

import org.springframework.data.redis.core.Cursor;
import org.springframework.data.redis.core.ScanOptions;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.json.JsonMapper;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

/**
 * 公开读接口的 Redis 缓存。
 *
 * <p>命中直接返回缓存 JSON，未命中回源数据库并写回；Redis 不可用时自动降级为直查，
 * 不影响接口可用性。所有写请求完成后清空 {@code gs:pub:*}，用 TTL 兜底。</p>
 */
@Component
public class PublicApiCache {

    private static final String PREFIX = "gs:pub:";
    private static final String SCAN_PATTERN = PREFIX + "*";
    private static final int SCAN_COUNT = 200;
    private static final long CLEAR_THROTTLE_MILLIS = 1000L;

    private final StringRedisTemplate redisTemplate;
    private final JsonMapper jsonMapper;

    private volatile long lastClearAt = 0L;

    public PublicApiCache(StringRedisTemplate redisTemplate, JsonMapper jsonMapper) {
        this.redisTemplate = redisTemplate;
        this.jsonMapper = jsonMapper;
    }

    public <T> T getOrLoad(String key, Duration ttl, TypeReference<T> type, Supplier<T> loader) {
        String cacheKey = PREFIX + key;
        try {
            String cached = redisTemplate.opsForValue().get(cacheKey);
            if (cached != null && !cached.isEmpty()) {
                return jsonMapper.readValue(cached, type);
            }
        } catch (Exception ignored) {
            // 缓存读取失败时回源，不阻断请求
        }
        T value = loader.get();
        try {
            redisTemplate.opsForValue().set(cacheKey, jsonMapper.writeValueAsString(value), ttl);
        } catch (Exception ignored) {
            // 写入失败时靠回源兜底
        }
        return value;
    }

    /**
     * 写请求后清空公开缓存；1 秒内多次写只清一次，避免连点造成无谓扫描。
     */
    public void clear() {
        long now = System.currentTimeMillis();
        if (now - lastClearAt < CLEAR_THROTTLE_MILLIS) {
            return;
        }
        lastClearAt = now;
        try {
            ScanOptions options = ScanOptions.scanOptions().match(SCAN_PATTERN).count(SCAN_COUNT).build();
            List<String> batch = new ArrayList<>(SCAN_COUNT);
            try (Cursor<String> cursor = redisTemplate.scan(options)) {
                while (cursor.hasNext()) {
                    batch.add(cursor.next());
                    if (batch.size() >= SCAN_COUNT) {
                        redisTemplate.delete(batch);
                        batch.clear();
                    }
                }
            }
            if (!batch.isEmpty()) {
                redisTemplate.delete(batch);
            }
        } catch (Exception ignored) {
            // 清理失败时依赖 TTL 自然过期
        }
    }
}
