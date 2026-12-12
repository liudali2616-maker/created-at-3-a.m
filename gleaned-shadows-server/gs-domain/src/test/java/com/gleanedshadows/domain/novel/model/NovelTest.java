package com.gleanedshadows.domain.novel.model;

import com.gleanedshadows.common.exception.BizException;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class NovelTest {

    @Test
    void cannotPublishWithoutChapters() {
        Novel novel = draft();

        assertThatThrownBy(novel::publish)
                .isInstanceOf(BizException.class)
                .hasMessageContaining("至少 1 个章节");
    }

    @Test
    void publishAndOfflineTransitions() {
        Novel novel = draft();
        novel.applyImport(new NovelStats(3200, 3, 100L, 3, "第三章 地下室的灯"));

        novel.publish();
        assertThat(novel.status()).isEqualTo(NovelStatus.PUBLISHED);
        assertThat(novel.publishedAt()).isNotNull();
        assertThat(novel.canDelete()).isFalse();

        novel.offline();
        assertThat(novel.status()).isEqualTo(NovelStatus.OFFLINE);
        assertThat(novel.status().isVisible()).isFalse();
        assertThat(novel.canDelete()).isTrue();

        novel.publish();
        assertThat(novel.status()).isEqualTo(NovelStatus.PUBLISHED);
    }

    @Test
    void draftCanBeDeleted() {
        Novel novel = draft();

        assertThat(novel.canDelete()).isTrue();
        assertThat(novel.status().isVisible()).isFalse();
    }

    @Test
    void importUpdatesStatsAndLatestChapter() {
        Novel novel = draft();

        novel.applyImport(new NovelStats(1024, 2, 88L, 2, "第二章 转折"));

        assertThat(novel.wordCount()).isEqualTo(1024);
        assertThat(novel.chapterCount()).isEqualTo(2);
        assertThat(novel.latestChapterId()).isEqualTo(88L);
        assertThat(novel.latestChapterSeq()).isEqualTo(2);
        assertThat(novel.latestChapterTitle()).isEqualTo("第二章 转折");
    }

    private Novel draft() {
        return Novel.create(1L, "凌晨三点", "陈默", "", "一个发生在凌晨三点的故事",
                1L, List.of("悬疑"), NovelStatus.DRAFT, null);
    }
}
