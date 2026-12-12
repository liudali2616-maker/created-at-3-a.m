package com.gleanedshadows.domain.novel.model;

/**
 * 待入库章节：主键与序号由应用层生成，正文随草稿一起落库。
 */
public record ChapterDraft(Long id, Long volumeId, int seq, String title, String content, int wordCount) {
}
