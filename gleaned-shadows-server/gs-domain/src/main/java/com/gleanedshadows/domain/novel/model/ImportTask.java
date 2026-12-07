package com.gleanedshadows.domain.novel.model;

import java.time.LocalDateTime;

/**
 * 导入任务留痕，用于预览/确认幂等与失败排查。
 */
public class ImportTask {

    private final Long id;
    private final String fileKey;
    private String fileName;
    private long fileSize;
    private String encoding;
    private ImportTaskStatus status;
    private Long novelId;
    private int totalChapters;
    private String errorMsg;
    private final Long createdBy;
    private final LocalDateTime createdAt;
    private LocalDateTime finishedAt;

    public ImportTask(Long id, String fileKey, String fileName, long fileSize, String encoding,
                      ImportTaskStatus status, Long novelId, int totalChapters, String errorMsg,
                      Long createdBy, LocalDateTime createdAt, LocalDateTime finishedAt) {
        this.id = id;
        this.fileKey = fileKey;
        this.fileName = fileName;
        this.fileSize = fileSize;
        this.encoding = encoding == null ? "" : encoding;
        this.status = status;
        this.novelId = novelId;
        this.totalChapters = totalChapters;
        this.errorMsg = errorMsg == null ? "" : errorMsg;
        this.createdBy = createdBy;
        this.createdAt = createdAt == null ? LocalDateTime.now() : createdAt;
        this.finishedAt = finishedAt;
    }

    public static ImportTask parsed(Long id, String fileKey, String fileName, long fileSize,
                                    String encoding, Long createdBy) {
        return new ImportTask(id, fileKey, fileName, fileSize, encoding, ImportTaskStatus.PARSED,
                null, 0, "", createdBy, LocalDateTime.now(), null);
    }

    /**
     * 同一文件重复预览时刷新元信息，仍保持 PARSED。
     */
    public void refresh(String fileName, long fileSize, String encoding) {
        this.fileName = fileName;
        this.fileSize = fileSize;
        this.encoding = encoding == null ? "" : encoding;
        this.errorMsg = "";
    }

    /**
     * 失败任务重新预览时复位为 PARSED。
     */
    public void reparse(String fileName, long fileSize, String encoding, int totalChapters) {
        refresh(fileName, fileSize, encoding);
        this.status = ImportTaskStatus.PARSED;
        this.novelId = null;
        this.totalChapters = totalChapters;
        this.finishedAt = null;
    }

    public void markParsed(int totalChapters) {
        this.status = ImportTaskStatus.PARSED;
        this.totalChapters = totalChapters;
        this.finishedAt = null;
    }

    public void markSuccess(Long novelId, int totalChapters) {
        this.status = ImportTaskStatus.SUCCESS;
        this.novelId = novelId;
        this.totalChapters = totalChapters;
        this.finishedAt = LocalDateTime.now();
    }

    public void markFailed(String errorMsg) {
        this.status = ImportTaskStatus.FAILED;
        this.errorMsg = errorMsg == null ? "" : errorMsg;
        this.finishedAt = LocalDateTime.now();
    }

    public boolean isParsed() {
        return status == ImportTaskStatus.PARSED;
    }

    public boolean isSuccess() {
        return status == ImportTaskStatus.SUCCESS;
    }

    public Long id() {
        return id;
    }

    public String fileKey() {
        return fileKey;
    }

    public String fileName() {
        return fileName;
    }

    public long fileSize() {
        return fileSize;
    }

    public String encoding() {
        return encoding;
    }

    public ImportTaskStatus status() {
        return status;
    }

    public Long novelId() {
        return novelId;
    }

    public int totalChapters() {
        return totalChapters;
    }

    public String errorMsg() {
        return errorMsg;
    }

    public Long createdBy() {
        return createdBy;
    }

    public LocalDateTime createdAt() {
        return createdAt;
    }

    public LocalDateTime finishedAt() {
        return finishedAt;
    }
}
