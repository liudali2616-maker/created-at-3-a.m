package com.gleanedshadows.common.result;

import java.util.List;

/**
 * 统一分页结构。
 */
public record PageResult<T>(long page, long size, long total, long pages, List<T> records) {

    public static <T> PageResult<T> of(long page, long size, long total, List<T> records) {
        long safeSize = size <= 0 ? 10 : size;
        long pages = total == 0 ? 1 : (total + safeSize - 1) / safeSize;
        return new PageResult<>(page, safeSize, total, pages, records);
    }
}
