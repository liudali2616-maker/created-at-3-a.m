package com.gleanedshadows.application.stats;

import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.domain.novel.model.ImportTask;
import com.gleanedshadows.domain.novel.model.Novel;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.ImportTaskRepository;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class StatsQueryService {

    private final NovelRepository novelRepository;
    private final ImportTaskRepository importTaskRepository;

    public StatsQueryService(NovelRepository novelRepository,
                             ImportTaskRepository importTaskRepository) {
        this.novelRepository = novelRepository;
        this.importTaskRepository = importTaskRepository;
    }

    public StatsOverviewDTO overview() {
        List<RecentImportDTO> recentImports = importTaskRepository.findRecent(5).stream()
                .map(this::toRecent)
                .toList();
        List<HotNovelDTO> hotNovels = novelRepository.findHot(5).stream()
                .map(this::toHot)
                .toList();
        return new StatsOverviewDTO(
                novelRepository.count(null),
                novelRepository.countByStatus(NovelStatus.PUBLISHED),
                novelRepository.sumChapterCount(),
                novelRepository.sumViewCount(),
                recentImports,
                hotNovels);
    }

    private RecentImportDTO toRecent(ImportTask task) {
        return new RecentImportDTO(task.id(), task.fileName(), task.status().name(),
                task.totalChapters(), task.createdAt());
    }

    private HotNovelDTO toHot(Novel novel) {
        return new HotNovelDTO(novel.id(), novel.title(), novel.authorName(),
                novel.viewCount(), novel.bookshelfCount());
    }

    public record StatsOverviewDTO(long novelTotal, long publishedTotal, long chapterTotal,
                                   long viewTotal, List<RecentImportDTO> recentImports,
                                   List<HotNovelDTO> hotNovels) {
    }

    public record RecentImportDTO(Long id, String fileName, String status, int totalChapters,
                                  LocalDateTime createdAt) {
    }

    public record HotNovelDTO(Long id, String title, String authorName, long viewCount,
                              int bookshelfCount) {
    }
}
