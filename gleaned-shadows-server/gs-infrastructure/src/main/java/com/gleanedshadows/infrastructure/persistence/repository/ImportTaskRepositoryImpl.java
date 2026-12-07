package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.novel.model.ImportTask;
import com.gleanedshadows.domain.novel.model.ImportTaskStatus;
import com.gleanedshadows.domain.novel.repository.ImportTaskRepository;
import com.gleanedshadows.infrastructure.persistence.converter.ImportTaskConverter;
import com.gleanedshadows.infrastructure.persistence.entity.ImportTaskDO;
import com.gleanedshadows.infrastructure.persistence.mapper.ImportTaskMapper;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class ImportTaskRepositoryImpl implements ImportTaskRepository {

    private final ImportTaskMapper importTaskMapper;

    public ImportTaskRepositoryImpl(ImportTaskMapper importTaskMapper) {
        this.importTaskMapper = importTaskMapper;
    }

    @Override
    public void insert(ImportTask task) {
        importTaskMapper.insert(ImportTaskConverter.toDO(task));
    }

    @Override
    public void update(ImportTask task) {
        importTaskMapper.updateById(ImportTaskConverter.toDO(task));
    }

    @Override
    public Optional<ImportTask> findById(Long id) {
        return Optional.ofNullable(importTaskMapper.selectById(id))
                .map(ImportTaskConverter::toDomain);
    }

    @Override
    public Optional<ImportTask> findByFileKey(String fileKey) {
        return Optional.ofNullable(importTaskMapper.selectOne(Wrappers.<ImportTaskDO>lambdaQuery()
                        .eq(ImportTaskDO::getFileKey, fileKey)))
                .map(ImportTaskConverter::toDomain);
    }

    @Override
    public List<ImportTask> findRecent(int limit) {
        return importTaskMapper.selectList(Wrappers.<ImportTaskDO>lambdaQuery()
                        .orderByDesc(ImportTaskDO::getCreatedAt)
                        .last("LIMIT " + Math.max(1, limit)))
                .stream()
                .map(ImportTaskConverter::toDomain)
                .toList();
    }

    @Override
    public boolean markSuccessIfParsed(Long taskId, Long novelId, int totalChapters) {
        int rows = importTaskMapper.update(null, Wrappers.<ImportTaskDO>lambdaUpdate()
                .eq(ImportTaskDO::getId, taskId)
                .eq(ImportTaskDO::getStatus, ImportTaskStatus.PARSED.name())
                .set(ImportTaskDO::getStatus, ImportTaskStatus.SUCCESS.name())
                .set(ImportTaskDO::getNovelId, novelId)
                .set(ImportTaskDO::getTotalChapters, totalChapters)
                .set(ImportTaskDO::getFinishedAt, LocalDateTime.now()));
        return rows > 0;
    }

    @Override
    public void markFailed(Long taskId, String errorMsg) {
        importTaskMapper.update(null, Wrappers.<ImportTaskDO>lambdaUpdate()
                .eq(ImportTaskDO::getId, taskId)
                .set(ImportTaskDO::getStatus, ImportTaskStatus.FAILED.name())
                .set(ImportTaskDO::getErrorMsg, TextUtils.truncate(errorMsg, 500))
                .set(ImportTaskDO::getFinishedAt, LocalDateTime.now()));
    }
}
