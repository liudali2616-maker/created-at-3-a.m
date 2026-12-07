package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.novel.model.ImportTask;
import com.gleanedshadows.domain.novel.model.ImportTaskStatus;
import com.gleanedshadows.infrastructure.persistence.entity.ImportTaskDO;

public final class ImportTaskConverter {

    private ImportTaskConverter() {
    }

    public static ImportTask toDomain(ImportTaskDO record) {
        return new ImportTask(record.getId(), record.getFileKey(), record.getFileName(),
                record.getFileSize() == null ? 0L : record.getFileSize(),
                record.getEncoding(), ImportTaskStatus.valueOf(record.getStatus()),
                record.getNovelId(), record.getTotalChapters() == null ? 0 : record.getTotalChapters(),
                record.getErrorMsg(), record.getCreatedBy(), record.getCreatedAt(),
                record.getFinishedAt());
    }

    public static ImportTaskDO toDO(ImportTask task) {
        ImportTaskDO record = new ImportTaskDO();
        record.setId(task.id());
        record.setNovelId(task.novelId());
        record.setFileKey(task.fileKey());
        record.setFileName(task.fileName());
        record.setFileSize(task.fileSize());
        record.setEncoding(task.encoding());
        record.setStatus(task.status().name());
        record.setTotalChapters(task.totalChapters());
        record.setErrorMsg(task.errorMsg());
        record.setCreatedBy(task.createdBy());
        record.setCreatedAt(task.createdAt());
        record.setFinishedAt(task.finishedAt());
        return record;
    }
}
