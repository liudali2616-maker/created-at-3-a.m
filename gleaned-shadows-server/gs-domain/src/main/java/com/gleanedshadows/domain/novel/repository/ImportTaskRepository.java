package com.gleanedshadows.domain.novel.repository;

import com.gleanedshadows.domain.novel.model.ImportTask;

import java.util.List;
import java.util.Optional;

public interface ImportTaskRepository {

    void insert(ImportTask task);

    void update(ImportTask task);

    Optional<ImportTask> findById(Long id);

    Optional<ImportTask> findByFileKey(String fileKey);

    List<ImportTask> findRecent(int limit);

    /**
     * 仅当任务仍为 PARSED 时标记成功，返回 false 表示已被并发确认。
     */
    boolean markSuccessIfParsed(Long taskId, Long novelId, int totalChapters);

    void markFailed(Long taskId, String errorMsg);
}
