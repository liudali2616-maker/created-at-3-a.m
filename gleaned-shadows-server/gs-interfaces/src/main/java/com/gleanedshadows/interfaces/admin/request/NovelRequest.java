package com.gleanedshadows.interfaces.admin.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.util.List;

/**
 * 小说创建/更新请求体。
 */
public record NovelRequest(
        @NotBlank(message = "书名不能为空")
        @Size(max = 80, message = "书名不超过 80 字")
        String title,
        @NotBlank(message = "作者名不能为空")
        @Size(max = 40, message = "作者名不超过 40 字")
        String authorName,
        @Size(max = 512, message = "封面地址不超过 512 字符")
        String coverUrl,
        @Size(max = 1200, message = "简介不超过 1200 字")
        String summary,
        @NotNull(message = "请选择分类")
        Long categoryId,
        List<String> tags
) {
}
