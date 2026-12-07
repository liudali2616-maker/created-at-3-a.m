package com.gleanedshadows.common.result;

/**
 * 统一业务错误码，与 docs/02-技术架构设计.md §10.2 对齐。
 */
public enum ErrorCode {

    SUCCESS(0, 200, "ok"),
    BAD_REQUEST(40001, 400, "参数校验失败"),
    MEMBER_UNAUTHORIZED(40101, 401, "成员未登录"),
    ADMIN_UNAUTHORIZED(40102, 401, "管理员未登录"),
    FORBIDDEN(40301, 403, "无权限"),
    NOT_FOUND(40401, 404, "资源不存在"),
    CONFLICT(40901, 409, "状态冲突或重复操作"),
    TOO_MANY_REQUESTS(42901, 429, "请求过于频繁"),
    SYSTEM_ERROR(50000, 500, "系统异常"),
    NOVEL_NOT_PUBLISHED(60001, 404, "小说未发布或已下线"),
    IMPORT_PARSE_FAILED(60002, 400, "文件解析失败"),
    IMPORT_FILE_INVALID(60003, 400, "文件类型或大小不合法"),
    IMPORT_DUPLICATE(60004, 409, "导入任务重复确认");

    private final int code;
    private final int httpStatus;
    private final String message;

    ErrorCode(int code, int httpStatus, String message) {
        this.code = code;
        this.httpStatus = httpStatus;
        this.message = message;
    }

    public int code() {
        return code;
    }

    public int httpStatus() {
        return httpStatus;
    }

    public String message() {
        return message;
    }
}
