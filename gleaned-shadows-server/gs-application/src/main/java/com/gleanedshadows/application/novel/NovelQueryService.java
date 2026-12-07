package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Locale;

@Service
public class NovelQueryService {

    private final NovelRepository novelRepository;

    public NovelQueryService(NovelRepository novelRepository) {
        this.novelRepository = novelRepository;
    }

    public PageResult<NovelDTO> page(long page, long size, String keyword, Long categoryId,
                                     String status) {
        return queryPage(page, size, keyword, categoryId, parseStatus(status), null);
    }

    /**
     * 用户端书库：仅已发布，支持 latest / hot 排序。
     */
    public PageResult<NovelDTO> publicPage(long page, long size, String keyword, Long categoryId,
                                           String sort) {
        String safeSort = "hot".equalsIgnoreCase(sort) ? "hot" : "latest";
        return queryPage(page, size, keyword, categoryId, NovelStatus.PUBLISHED, safeSort);
    }

    private PageResult<NovelDTO> queryPage(long page, long size, String keyword, Long categoryId,
                                           NovelStatus status, String sort) {
        long safePage = Math.max(1, page);
        long safeSize = Math.min(100, Math.max(1, size));
        NovelQuery query = new NovelQuery(
                TextUtils.isBlank(keyword) ? null : keyword.trim(),
                status, categoryId, sort);
        long total = novelRepository.count(query);
        List<NovelDTO> records = total == 0
                ? List.of()
                : novelRepository.findPage(query, (safePage - 1) * safeSize, safeSize).stream()
                        .map(NovelAssembler::toDTO)
                        .toList();
        return PageResult.of(safePage, safeSize, total, records);
    }

    public NovelDTO get(Long id) {
        Novel novel = novelRepository.findById(id)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        return NovelAssembler.toDTO(novel);
    }

    /**
     * 用户端详情：仅已发布可见，未发布一律 404。
     */
    public NovelDTO publicGet(Long id) {
        Novel novel = novelRepository.findById(id)
                .filter(item -> item.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        return NovelAssembler.toDTO(novel);
    }

    private NovelStatus parseStatus(String status) {
        if (TextUtils.isBlank(status)) {
            return null;
        }
        try {
            return NovelStatus.valueOf(status.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException exception) {
            throw new BizException(ErrorCode.BAD_REQUEST, "状态参数不合法", null);
        }
    }
}
