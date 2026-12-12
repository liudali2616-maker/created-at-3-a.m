package com.gleanedshadows.interfaces.config;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.json.JsonMapper;

import java.time.Duration;
import java.util.List;
import java.util.function.Supplier;

/**
 * 用户态读接口的 Redis 缓存（书架、个人页等）。
 *
 * <p>与公开缓存分开命名空间（{@code gs:u:}），写操作可按会员精确失效，
 * 不会被后台的公开数据变更整片清掉。</p>
 */
@Component
public class UserApiCache {

    private static final String PREFIX = "gs:u:";

    private final StringRedisTemplate redisTemplate;
    private final JsonMapper jsonMapper;

    public UserApiCache(StringRedisTemplate redisTemplate, JsonMapper jsonMapper) {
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
            // 缓存不可用时回源
        }
        T value = loader.get();
        try {
            redisTemplate.opsForValue().set(cacheKey, jsonMapper.writeValueAsString(value), ttl);
        } catch (Exception ignored) {
            // 写入失败不影响业务
        }
        return value;
    }

    public void evict(String key) {
        try {
            redisTemplate.delete(PREFIX + key);
        } catch (Exception ignored) {
            // 删除失败时依赖 TTL 兜底
        }
    }

    public void evictAll(List<String> keys) {
        if (keys == null || keys.isEmpty()) {
            return;
        }
        try {
            redisTemplate.delete(keys.stream().map(key -> PREFIX + key).toList());
        } catch (Exception ignored) {
            // 同上
        }
    }
}
