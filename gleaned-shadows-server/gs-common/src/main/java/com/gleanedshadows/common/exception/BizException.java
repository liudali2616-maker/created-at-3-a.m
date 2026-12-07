package com.gleanedshadows.common.exception;

import com.gleanedshadows.common.result.ErrorCode;

/**
 * 业务异常，携带错误码与可选响应数据（例如重复导入时的已有 novelId）。
 */
public class BizException extends RuntimeException {

    private final ErrorCode errorCode;
    private final transient Object data;

    public BizException(ErrorCode errorCode) {
        this(errorCode, errorCode.message(), null);
    }

    public BizException(ErrorCode errorCode, Object data) {
        this(errorCode, errorCode.message(), data);
    }

    public BizException(ErrorCode errorCode, String message, Object data) {
        super(message);
        this.errorCode = errorCode;
        this.data = data;
    }

    public ErrorCode errorCode() {
        return errorCode;
    }

    public Object data() {
        return data;
    }
}
