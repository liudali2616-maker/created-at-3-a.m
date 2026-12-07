package com.gleanedshadows.application.novel;

import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.category.model.Category;
import com.gleanedshadows.domain.category.repository.CategoryRepository;

import java.util.LinkedHashSet;
import java.util.List;

/**
 * 小说元信息校验与归一化，新建与导入确认共用。
 */
final class NovelMetadataValidator {

    private NovelMetadataValidator() {
    }

    static NovelMetadata normalize(String title, String authorName, String coverUrl, String summary,
                                   Long categoryId, List<String> tags,
                                   CategoryRepository categoryRepository) {
        String safeTitle = TextUtils.trimToEmpty(title);
        if (safeTitle.isEmpty() || safeTitle.length() > 80) {
            throw new BizException(ErrorCode.BAD_REQUEST, "书名不能为空且不超过 80 字", null);
        }
        String safeAuthor = TextUtils.trimToEmpty(authorName);
        if (safeAuthor.isEmpty() || safeAuthor.length() > 40) {
            throw new BizException(ErrorCode.BAD_REQUEST, "作者不能为空且不超过 40 字", null);
        }
        String safeCover = TextUtils.trimToEmpty(coverUrl);
        if (safeCover.length() > 512) {
            throw new BizException(ErrorCode.BAD_REQUEST, "封面地址不超过 512 字符", null);
        }
        String safeSummary = TextUtils.trimToEmpty(summary);
        if (safeSummary.length() > 1200) {
            throw new BizException(ErrorCode.BAD_REQUEST, "简介不超过 1200 字", null);
        }
        if (categoryId == null) {
            throw new BizException(ErrorCode.BAD_REQUEST, "请选择分类", null);
        }
        Category category = categoryRepository.findById(categoryId)
                .orElseThrow(() -> new BizException(ErrorCode.BAD_REQUEST, "分类不存在", null));
        if (!category.isEnabled()) {
            throw new BizException(ErrorCode.BAD_REQUEST, "分类已停用", null);
        }
        List<String> safeTags = normalizeTags(tags);
        return new NovelMetadata(safeTitle, safeAuthor, safeCover, safeSummary, categoryId, safeTags);
    }

    private static List<String> normalizeTags(List<String> tags) {
        if (tags == null || tags.isEmpty()) {
            return List.of();
        }
        LinkedHashSet<String> unique = new LinkedHashSet<>();
        for (String tag : tags) {
            String safeTag = TextUtils.trimToEmpty(tag);
            if (safeTag.isEmpty()) {
                continue;
            }
            if (safeTag.length() > 10) {
                throw new BizException(ErrorCode.BAD_REQUEST, "单个标签不超过 10 字", null);
            }
            unique.add(safeTag);
        }
        if (unique.size() > 5) {
            throw new BizException(ErrorCode.BAD_REQUEST, "标签最多 5 个", null);
        }
        return List.copyOf(unique);
    }

    record NovelMetadata(String title, String authorName, String coverUrl, String summary,
                         Long categoryId, List<String> tags) {
    }
}
