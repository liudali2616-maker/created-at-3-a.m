package com.gleanedshadows.application.bookshelf;

import com.gleanedshadows.application.novel.NovelAssembler;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.domain.bookshelf.model.BookshelfEntry;
import com.gleanedshadows.domain.bookshelf.model.ReadingProgress;
import com.gleanedshadows.domain.bookshelf.repository.BookshelfRepository;
import com.gleanedshadows.domain.bookshelf.repository.ReadingProgressRepository;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * 书架应用服务：管理成员收藏列表并同步维护作品收藏数。
 */
@Service
public class BookshelfService {

    private final BookshelfRepository bookshelfRepository;
    private final ReadingProgressRepository readingProgressRepository;
    private final NovelRepository novelRepository;

    public BookshelfService(BookshelfRepository bookshelfRepository,
                            ReadingProgressRepository readingProgressRepository,
                            NovelRepository novelRepository) {
        this.bookshelfRepository = bookshelfRepository;
        this.readingProgressRepository = readingProgressRepository;
        this.novelRepository = novelRepository;
    }

    public List<BookshelfItemDTO> list(Long memberId) {
        List<BookshelfEntry> entries = bookshelfRepository.findByMemberId(memberId);
        if (entries.isEmpty()) {
            return List.of();
        }
        Set<Long> novelIds = entries.stream()
                .map(BookshelfEntry::novelId)
                .collect(Collectors.toSet());
        Map<Long, Novel> novelMap = novelRepository.findByIds(novelIds).stream()
                .collect(Collectors.toMap(Novel::id, Function.identity()));
        Map<Long, ReadingProgress> progressMap = readingProgressRepository.findByMemberId(memberId)
                .stream().collect(Collectors.toMap(ReadingProgress::novelId, Function.identity()));
        return entries.stream()
                .map(entry -> toItem(entry, novelMap.get(entry.novelId()), progressMap.get(entry.novelId())))
                .filter(item -> item != null)
                .toList();
    }

    public boolean inShelf(Long memberId, Long novelId) {
        return bookshelfRepository.findByMemberAndNovel(memberId, novelId).isPresent();
    }

    @Transactional
    public void add(Long memberId, Long novelId) {
        Novel novel = novelRepository.findById(novelId)
                .filter(item -> item.status() == NovelStatus.PUBLISHED)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "小说不存在", null));
        if (bookshelfRepository.findByMemberAndNovel(memberId, novel.id()).isPresent()) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        if (bookshelfRepository.insert(new BookshelfEntry(Ids.nextId(), memberId, novel.id(), now, now))) {
            novelRepository.adjustBookshelfCount(novel.id(), 1);
        }
    }

    @Transactional
    public void remove(Long memberId, Long novelId) {
        if (bookshelfRepository.delete(memberId, novelId)) {
            novelRepository.adjustBookshelfCount(novelId, -1);
        }
    }

    private BookshelfItemDTO toItem(BookshelfEntry entry, Novel novel, ReadingProgress progress) {
        if (novel == null || novel.status() != NovelStatus.PUBLISHED) {
            return null;
        }
        NovelDTO novelDTO = NovelAssembler.toDTO(novel);
        if (progress == null) {
            return new BookshelfItemDTO(novelDTO, null, null, 0, entry.updatedAt());
        }
        return new BookshelfItemDTO(novelDTO, progress.chapterId(), progress.chapterSeq(),
                progress.percent(), entry.updatedAt());
    }

    /**
     * 书架条目视图。percent 为千分比（0-1000）。
     */
    public record BookshelfItemDTO(NovelDTO novel, Long lastChapterId, Integer lastChapterSeq,
                                   int percent, LocalDateTime updatedAt) {
    }
}
