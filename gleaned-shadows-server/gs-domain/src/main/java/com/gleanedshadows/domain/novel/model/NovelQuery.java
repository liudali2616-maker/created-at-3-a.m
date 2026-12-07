package com.gleanedshadows.domain.novel.model;

/**
 * 小说列表筛选条件。
 *
 * @param keyword    书名/作者关键词
 * @param status     状态过滤
 * @param categoryId 分类过滤
 * @param sort       排序：latest（默认，按更新时间）/ hot（按阅读量）
 */
public record NovelQuery(String keyword, NovelStatus status, Long categoryId, String sort) {

    public static final String SORT_LATEST = "latest";
    public static final String SORT_HOT = "hot";

    public boolean hot() {
        return SORT_HOT.equalsIgnoreCase(sort);
    }
}
