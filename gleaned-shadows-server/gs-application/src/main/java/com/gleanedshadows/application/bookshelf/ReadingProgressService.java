package com.gleanedshadows.application.bookshelf;

import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.domain.bookshelf.model.ReadingProgress;
import com.gleanedshadows.domain.bookshelf.repository.ReadingProgressRepository;
import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.ChapterRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * 阅读进度服务。percent 以千分比（0-1000）存储，避免浮点精度误差。
 */
@Service
public class ReadingProgressService {

    private final ReadingProgressRepository readingProgressRepository;
    private final NovelRepository novelRepository;
    private final ChapterRepository chapterRepository;

    public ReadingProgressService(ReadingProgressRepository readingProgressRepository,
                                  NovelRepository novelRepository,
                                  ChapterRepository chapterRepository) {
        this.readingProgressRepository = readingProgressRepository;
        this.novelRepository = novelRepository;
        this.chapterRepository = chapterRepository;
    }

    @Transactional
    public void save(Long memberId, Long novelId, Long chapterId) {
        Novel novel = novelRepository.findById(novelId)
                .filter(item -> item.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        Chapter chapter = chapterRepository.findMetaById(chapterId)
                .filter(item -> item.novelId().equals(novel.id()))
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "章节不存在", null));
        int percent = novel.chapterCount() <= 0
                ? 0
                : (int) Math.min(1000, Math.round(chapter.seq() * 1000.0 / novel.chapterCount()));
        readingProgressRepository.save(new ReadingProgress(null, memberId, novel.id(), chapter.id(),
                chapter.seq(), percent, LocalDateTime.now()));
    }
}
