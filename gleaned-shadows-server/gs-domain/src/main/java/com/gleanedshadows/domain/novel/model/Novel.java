package com.gleanedshadows.domain.novel.model;

import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;

import java.time.LocalDateTime;
import java.util.List;

public class Novel {

    private final Long id;
    private String title;
    private String authorName;
    private String coverUrl;
    private String summary;
    private Long categoryId;
    private final Long authorMemberId;
    private List<String> tags;
    private NovelStatus status;
    private int wordCount;
    private int chapterCount;
    private long viewCount;
    private int bookshelfCount;
    private Long latestChapterId;
    private Integer latestChapterSeq;
    private String latestChapterTitle;
    private LocalDateTime publishedAt;
    private int version;
    private boolean deleted;
    private final LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    public Novel(Long id, String title, String authorName, String coverUrl, String summary,
                 Long categoryId, Long authorMemberId, List<String> tags, NovelStatus status,
                 int wordCount, int chapterCount, long viewCount, int bookshelfCount,
                 Long latestChapterId, Integer latestChapterSeq, String latestChapterTitle,
                 LocalDateTime publishedAt, int version, boolean deleted,
                 LocalDateTime createdAt, LocalDateTime updatedAt) {
        this.id = id;
        this.title = title;
        this.authorName = authorName;
        this.coverUrl = coverUrl;
        this.summary = summary;
        this.categoryId = categoryId;
        this.authorMemberId = authorMemberId;
        this.tags = tags == null ? List.of() : List.copyOf(tags);
        this.status = status;
        this.wordCount = wordCount;
        this.chapterCount = chapterCount;
        this.viewCount = viewCount;
        this.bookshelfCount = bookshelfCount;
        this.latestChapterId = latestChapterId;
        this.latestChapterSeq = latestChapterSeq;
        this.latestChapterTitle = latestChapterTitle;
        this.publishedAt = publishedAt;
        this.version = version;
        this.deleted = deleted;
        this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    public static Novel create(Long id, String title, String authorName, String coverUrl,
                               String summary, Long categoryId, List<String> tags, NovelStatus status,
                               Long authorMemberId) {
        LocalDateTime now = LocalDateTime.now();
        return new Novel(id, title, authorName, coverUrl, summary, categoryId, authorMemberId,
                tags, status, 0, 0, 0, 0, null, null, null,
                status == NovelStatus.PUBLISHED ? now : null, 0, false, now, now);
    }

    public void updateInfo(String title, String authorName, String coverUrl, String summary,
                           Long categoryId, List<String> tags) {
        this.title = title;
        this.authorName = authorName;
        this.coverUrl = coverUrl;
        this.summary = summary;
        this.categoryId = categoryId;
        this.tags = tags == null ? List.of() : List.copyOf(tags);
        this.updatedAt = LocalDateTime.now();
    }

    public void publish() {
        if (chapterCount < 1) {
            throw new BizException(ErrorCode.CONFLICT, "发布前请先导入或新增至少 1 个章节", null);
        }
        if (status == NovelStatus.PUBLISHED) {
            return;
        }
        status = NovelStatus.PUBLISHED;
        if (publishedAt == null) {
            publishedAt = LocalDateTime.now();
        }
        updatedAt = LocalDateTime.now();
    }

    public void offline() {
        if (status == NovelStatus.PUBLISHED) {
            status = NovelStatus.OFFLINE;
            updatedAt = LocalDateTime.now();
        }
    }

    public void applyImport(NovelStats stats) {
        this.wordCount = stats.wordCount();
        this.chapterCount = stats.chapterCount();
        this.latestChapterId = stats.latestChapterId();
        this.latestChapterSeq = stats.latestChapterSeq();
        this.latestChapterTitle = stats.latestChapterTitle();
        this.updatedAt = LocalDateTime.now();
    }

    public boolean canDelete() {
        return status == NovelStatus.DRAFT || status == NovelStatus.OFFLINE;
    }

    public Long id() {
        return id;
    }

    public String title() {
        return title;
    }

    public String authorName() {
        return authorName;
    }

    public String coverUrl() {
        return coverUrl;
    }

    public String summary() {
        return summary;
    }

    public Long categoryId() {
        return categoryId;
    }

    public Long authorMemberId() {
        return authorMemberId;
    }

    public List<String> tags() {
        return tags;
    }

    public NovelStatus status() {
        return status;
    }

    public int wordCount() {
        return wordCount;
    }

    public int chapterCount() {
        return chapterCount;
    }

    public long viewCount() {
        return viewCount;
    }

    public int bookshelfCount() {
        return bookshelfCount;
    }

    public Long latestChapterId() {
        return latestChapterId;
    }

    public Integer latestChapterSeq() {
        return latestChapterSeq;
    }

    public String latestChapterTitle() {
        return latestChapterTitle;
    }

    public LocalDateTime publishedAt() {
        return publishedAt;
    }

    public int version() {
        return version;
    }

    public boolean deleted() {
        return deleted;
    }

    public LocalDateTime createdAt() {
        return createdAt;
    }

    public LocalDateTime updatedAt() {
        return updatedAt;
    }
}
