package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.dto.ChapterDTO;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class ChapterQueryService {

    private final NovelRepository novelRepository;
    private final ChapterRepository chapterRepository;

    public ChapterQueryService(NovelRepository novelRepository, ChapterRepository chapterRepository) {
        this.novelRepository = novelRepository;
        this.chapterRepository = chapterRepository;
    }

    public List<ChapterDTO> list(Long novelId) {
        if (novelRepository.findById(novelId).isEmpty()) {
            throw new BizException(ErrorCode.NOT_FOUND, "小说不存在", null);
        }
        return chapterRepository.findByNovelId(novelId).stream()
                .map(NovelAssembler::toDTO)
                .toList();
    }

    public ChapterDetailDTO detail(Long novelId, Long chapterId) {
        if (novelRepository.findById(novelId).isEmpty()) {
            throw new BizException(ErrorCode.NOT_FOUND, "小说不存在", null);
        }
        return chapterRepository.findDetailById(chapterId)
                .filter(detail -> detail.novelId().equals(novelId))
                .map(NovelAssembler::toDTO)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
    }

    /**
     * 用户端目录：小说必须已发布。
     */
    public List<ChapterDTO> publicList(Long novelId) {
        novelRepository.findById(novelId)
                .filter(novel -> novel.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        return chapterRepository.findByNovelId(novelId).stream()
                .map(NovelAssembler::toDTO)
                .toList();
    }

    /**
     * 用户端正文：章节所属小说必须已发布。
     *
     * <p>阅读量不在这里累加：正文接口有 Redis 缓存，命中缓存时也要计数，
     * 因此由调用方对每次请求调用 {@link #incrementView(Long)}。</p>
     */
    public ChapterDetailDTO publicDetail(Long chapterId) {
        ChapterDetail detail = chapterRepository.findDetailById(chapterId)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
        novelRepository.findById(detail.novelId())
                .filter(novel -> novel.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
        return NovelAssembler.toDTO(detail);
    }

    /**
     * 阅读量 +1（仓储实现内部走 Redis 计数，定时批量回写数据库）。
     */
    public void incrementView(Long novelId) {
        novelRepository.incrementViewCount(novelId);
    }
}
