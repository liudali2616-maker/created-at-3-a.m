package com.gleanedshadows.domain.novel.service;

import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * 分章黄金样例回归：样例文件位于 src/test/resources/novels。
 */
class DefaultChapterSplitterTest {

    private final DefaultChapterSplitter splitter = new DefaultChapterSplitter();
    private final SplitOptions defaults = SplitOptions.defaults();

    @Test
    void standardTxtSplitsByChineseChapterTitle() throws IOException {
        SplitResult result = splitter.split(readUtf8("standard.txt"), defaults);

        assertThat(result.chapters()).hasSize(3);
        assertThat(result.chapters()).extracting(SplitChapter::title)
                .containsExactly("第一章 雨夜来客", "第二章 笔记里的名字", "第三章 地下室的灯");
        assertThat(result.chapters()).extracting(SplitChapter::tempId)
                .containsExactly("c1", "c2", "c3");
        assertThat(result.chapters()).allSatisfy(chapter -> {
            assertThat(chapter.wordCount()).isGreaterThan(200);
            assertThat(chapter.preview()).isNotBlank();
        });
        assertThat(result.chapters().get(0).content()).doesNotContain("第二章 笔记里的名字");
        assertThat(result.warnings()).isEmpty();
    }

    @Test
    void specialTitlesAreRecognized() throws IOException {
        SplitResult result = splitter.split(readUtf8("special.txt"), defaults);

        assertThat(result.chapters()).extracting(SplitChapter::title)
                .containsExactly("序章 旧信", "第一章 归途", "番外 灯下");
        assertThat(result.warnings()).isEmpty();
    }

    @Test
    void markdownHeadingsAreRecognized() throws IOException {
        SplitResult result = splitter.split(readUtf8("markdown.md"), defaults);

        assertThat(result.chapters()).extracting(SplitChapter::title)
                .containsExactly("第一章 风起", "第二章 雨落", "第三章 天明");
        assertThat(result.chapters()).allSatisfy(chapter ->
                assertThat(chapter.content()).doesNotStartWith("#"));
    }

    @Test
    void noTitleFallsBackToChunkSplitting() throws IOException {
        SplitResult result = splitter.split(readUtf8("no-title.txt"), defaults);

        assertThat(result.chapters()).hasSize(1);
        assertThat(result.chapters().get(0).title()).isEqualTo("第 1 节");
        assertThat(result.chapters().get(0).content()).contains("这是一段没有章节标题的旧稿");
        assertThat(result.warnings()).anySatisfy(warning ->
                assertThat(warning).contains("未识别到章节标题"));
    }

    @Test
    void shortChaptersAreMerged() throws IOException {
        SplitResult result = splitter.split(readUtf8("short.txt"), defaults);

        assertThat(result.chapters()).hasSize(1);
        assertThat(result.chapters().get(0).title()).isEqualTo("第二章 短二");
        assertThat(result.chapters().get(0).content())
                .contains("这是一段很短的正文")
                .contains("这是另一段同样很短的内容");
        assertThat(result.warnings()).anySatisfy(warning ->
                assertThat(warning).contains("已合并"));
    }

    @Test
    void longChapterIsSplit() throws IOException {
        SplitOptions options = new SplitOptions(50, 200, 3000, 60);
        SplitResult result = splitter.split(readUtf8("long.txt"), options);

        assertThat(result.chapters()).hasSize(3);
        assertThat(result.chapters()).extracting(SplitChapter::title)
                .containsExactly("第一章 长夜（上）", "第一章 长夜（中）", "第一章 长夜（下）");
        assertThat(result.warnings()).anySatisfy(warning ->
                assertThat(warning).contains("已拆分"));
    }

    @Test
    void prefaceIsMergedIntoFirstChapter() throws IOException {
        SplitResult result = splitter.split(readUtf8("mixed.txt"), defaults);

        assertThat(result.chapters()).hasSize(2);
        assertThat(result.chapters().get(0).title()).isEqualTo("第一章 开端");
        assertThat(result.chapters().get(0).content()).contains("这个故事开始之前");
        assertThat(result.chapters().get(1).title()).isEqualTo("第二章 转折");
    }

    @Test
    void gb18030TextIsReadableAfterDecoding() throws IOException {
        byte[] bytes;
        try (InputStream in = resource("gb18030.txt")) {
            bytes = in.readAllBytes();
        }
        String text = new String(bytes, Charset.forName("GB18030"));

        assertThat(text).contains("第一章 雪夜");
        SplitResult result = splitter.split(text, defaults);
        assertThat(result.chapters()).extracting(SplitChapter::title)
                .containsExactly("第一章 雪夜", "第二章 灯下");
    }

    @Test
    void emptyTextReturnsWarning() {
        SplitResult result = splitter.split("  \n\n ", defaults);

        assertThat(result.chapters()).isEmpty();
        assertThat(result.totalChars()).isZero();
        assertThat(result.warnings()).contains("文件内容为空");
    }

    @Test
    void sentenceLineIsNotTreatedAsTitle() {
        String text = "第一章 开端\n\n正文内容。\n\n他停下来，说了一句很长的话，这句话虽然出现在行首，但以句号结尾，因此不应该被识别成章节标题。\n";
        SplitResult result = splitter.split(text, defaults);

        assertThat(result.chapters()).hasSize(1);
        assertThat(result.chapters().get(0).content()).contains("因此不应该被识别成章节标题");
    }

    private String readUtf8(String name) throws IOException {
        try (InputStream in = resource(name)) {
            return new String(in.readAllBytes(), StandardCharsets.UTF_8);
        }
    }

    private InputStream resource(String name) {
        InputStream in = getClass().getResourceAsStream("/novels/" + name);
        assertThat(in).as("缺少测试样例 /novels/" + name).isNotNull();
        return in;
    }
}
