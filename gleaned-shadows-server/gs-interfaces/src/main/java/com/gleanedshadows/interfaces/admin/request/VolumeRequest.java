package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.Size;

/**
 * 卷创建/重命名请求体。
 */
public record VolumeRequest(
        @Size(max = 60, message = "卷名不超过 60 字")
        String title
) {
}
