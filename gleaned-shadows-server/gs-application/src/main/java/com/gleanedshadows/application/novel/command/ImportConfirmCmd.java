package com.gleanedshadows.application.novel.command;

import java.util.List;

/**
 * 确认导入命令。chapters 只回传 tempId/title/included，正文由服务端按 fileKey 重新切分。
 */
public record ImportConfirmCmd(String fileKey, Long novelId, String title, String authorName,
                               String coverUrl, String summary, Long categoryId, List<String> tags,
                               boolean publish, List<ImportChapterOverride> chapters) {
}
