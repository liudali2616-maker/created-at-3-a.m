package com.gleanedshadows.application.novel;

import com.gleanedshadows.application.novel.dto.ChapterDTO;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.domain.novel.model.Chapter;
import com.gleanedshadows.domain.novel.model.ChapterDetail;
import com.gleanedshadows.domain.novel.model.Novel;

public final class NovelAssembler {

    private NovelAssembler() {
    }

    public static NovelDTO toDTO(Novel novel) {
        return new NovelDTO(novel.id(), novel.title(), novel.authorName(), novel.coverUrl(),
                novel.summary(), novel.categoryId(), novel.tags(), novel.status().name(),
                novel.wordCount(), novel.chapterCount(), novel.viewCount(), novel.bookshelfCount(),
                novel.latestChapterId(), novel.latestChapterSeq(), novel.latestChapterTitle(),
                novel.publishedAt(), novel.createdAt(), novel.updatedAt());
    }

    public static ChapterDTO toDTO(Chapter chapter) {
        return new ChapterDTO(chapter.id(), chapter.novelId(), chapter.volumeId(), chapter.seq(), chapter.title(),
                chapter.wordCount(), chapter.createdAt(), chapter.updatedAt());
    }

    public static ChapterDetailDTO toDTO(ChapterDetail detail) {
        return new ChapterDetailDTO(detail.id(), detail.novelId(), detail.volumeId(), detail.seq(), detail.title(),
                detail.wordCount(), detail.content(), detail.createdAt(), detail.updatedAt());
    }
}
