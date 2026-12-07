package com.gleanedshadows.domain.novel.service;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 纯 Java 分章器：不依赖 Spring，便于用真实小说做黄金样例回归。
 */
public class DefaultChapterSplitter implements ChapterSplitter {

    private static final Pattern MARKDOWN_TITLE = Pattern.compile("^#{1,3}\\s+(.+?)\\s*#*$");
    private static final Pattern CHINESE_TITLE = Pattern.compile(
            "^第[0-9零〇一二三四五六七八九十百千万两]+[章回节卷篇](?:[\\s:：、.．·-].*)?$");
    private static final Pattern SPECIAL_TITLE = Pattern.compile(
            "^(?:序章|楔子|引子|前言|尾声|后记|番外)(?:[\\s:：、.．·-].*)?$");
    private static final Pattern SENTENCE_END = Pattern.compile("[。！？；!?;]");

    @Override
    public SplitResult split(String rawText, SplitOptions options) {
        String text = normalize(rawText);
        int totalChars = WordCounter.count(text);
        List<String> warnings = new ArrayList<>();
        if (text.isEmpty()) {
            return new SplitResult(List.of(), List.of("文件内容为空"), 0);
        }

        List<RawChapter> rawChapters = new ArrayList<>();
        String currentTitle = null;
        StringBuilder buffer = new StringBuilder();
        boolean hasTitle = false;

        for (String line : text.split("\n", -1)) {
            String title = matchTitle(line, options);
            if (title != null) {
                if (currentTitle != null) {
                    rawChapters.add(new RawChapter(currentTitle, buffer.toString().trim()));
                } else if (!buffer.toString().isBlank()) {
                    rawChapters.add(new RawChapter("", buffer.toString().trim()));
                }
                currentTitle = title;
                buffer.setLength(0);
                hasTitle = true;
            } else {
                buffer.append(line).append('\n');
            }
        }
        if (currentTitle != null) {
            rawChapters.add(new RawChapter(currentTitle, buffer.toString().trim()));
        } else if (!buffer.toString().isBlank()) {
            rawChapters.add(new RawChapter("", buffer.toString().trim()));
        }

        if (!hasTitle) {
            warnings.add("未识别到章节标题，已按约 " + options.noTitleChunkChars() + " 字自动切分");
            rawChapters = splitNoTitle(text, options.noTitleChunkChars());
        } else if (rawChapters.size() > 1 && rawChapters.get(0).title().isEmpty()) {
            RawChapter preface = rawChapters.remove(0);
            if (WordCounter.count(preface.content()) >= options.minChapterChars()) {
                rawChapters.add(0, new RawChapter("第 1 章", preface.content()));
            } else {
                RawChapter first = rawChapters.get(0);
                rawChapters.set(0, new RawChapter(first.title(), preface.content() + "\n\n" + first.content()));
            }
        }

        List<RawChapter> merged = mergeShortChapters(rawChapters, options, warnings);
        List<RawChapter> split = new ArrayList<>();
        for (RawChapter chapter : merged) {
            split.addAll(splitLongChapter(chapter, options, warnings));
        }

        List<SplitChapter> chapters = new ArrayList<>();
        for (int i = 0; i < split.size(); i++) {
            RawChapter raw = split.get(i);
            String title = raw.title().isBlank() ? "第 " + (i + 1) + " 章" : raw.title();
            chapters.add(SplitChapter.create(i + 1, title, raw.content()));
        }
        return new SplitResult(List.copyOf(chapters), List.copyOf(warnings), totalChars);
    }

    private String normalize(String rawText) {
        if (rawText == null) {
            return "";
        }
        String text = rawText.replace("\r\n", "\n").replace('\r', '\n');
        if (!text.isEmpty() && text.charAt(0) == '\uFEFF') {
            text = text.substring(1);
        }
        return text.replaceAll("\n{3,}", "\n\n").trim();
    }

    private String matchTitle(String line, SplitOptions options) {
        String trimmed = line.trim();
        if (trimmed.isEmpty() || trimmed.length() > options.titleMaxLength()) {
            return null;
        }
        Matcher markdown = MARKDOWN_TITLE.matcher(trimmed);
        if (markdown.matches()) {
            String title = markdown.group(1).trim();
            return title.isEmpty() ? null : title;
        }
        if (SENTENCE_END.matcher(trimmed).find()) {
            return null;
        }
        if (CHINESE_TITLE.matcher(trimmed).matches() || SPECIAL_TITLE.matcher(trimmed).matches()) {
            return trimmed;
        }
        return null;
    }

    private List<RawChapter> splitNoTitle(String text, int chunkChars) {
        List<RawChapter> chapters = new ArrayList<>();
        String[] paragraphs = text.split("\n\n");
        StringBuilder buffer = new StringBuilder();
        int bufferChars = 0;
        for (String paragraph : paragraphs) {
            int paragraphChars = WordCounter.count(paragraph);
            if (bufferChars > 0 && bufferChars + paragraphChars > chunkChars) {
                chapters.add(new RawChapter("第 " + (chapters.size() + 1) + " 节", buffer.toString().trim()));
                buffer.setLength(0);
                bufferChars = 0;
            }
            if (paragraphChars > chunkChars) {
                for (int start = 0; start < paragraph.length(); start += chunkChars) {
                    String part = paragraph.substring(start, Math.min(paragraph.length(), start + chunkChars));
                    chapters.add(new RawChapter("第 " + (chapters.size() + 1) + " 节", part.trim()));
                }
            } else {
                buffer.append(paragraph).append("\n\n");
                bufferChars += paragraphChars;
            }
        }
        if (!buffer.toString().isBlank()) {
            chapters.add(new RawChapter("第 " + (chapters.size() + 1) + " 节", buffer.toString().trim()));
        }
        return chapters;
    }

    private List<RawChapter> mergeShortChapters(List<RawChapter> chapters, SplitOptions options,
                                                List<String> warnings) {
        List<RawChapter> result = new ArrayList<>(chapters);
        boolean changed = true;
        while (changed) {
            changed = false;
            for (int i = 0; i < result.size(); i++) {
                RawChapter current = result.get(i);
                if (WordCounter.count(current.content()) >= options.minChapterChars()) {
                    continue;
                }
                if (result.size() == 1) {
                    break;
                }
                if (i + 1 < result.size()) {
                    RawChapter next = result.get(i + 1);
                    result.set(i + 1, new RawChapter(next.title(),
                            current.content() + "\n\n" + next.content()));
                    result.remove(i);
                } else {
                    RawChapter previous = result.get(i - 1);
                    result.set(i - 1, new RawChapter(previous.title(),
                            previous.content() + "\n\n" + current.content()));
                    result.remove(i);
                }
                warnings.add("章节「" + (current.title().isBlank() ? "未命名" : current.title())
                        + "」不足 " + options.minChapterChars() + " 字，已合并");
                changed = true;
                break;
            }
        }
        return result;
    }

    private List<RawChapter> splitLongChapter(RawChapter chapter, SplitOptions options,
                                              List<String> warnings) {
        if (WordCounter.count(chapter.content()) <= options.maxChapterChars()) {
            return List.of(chapter);
        }
        List<String> parts = new ArrayList<>();
        StringBuilder buffer = new StringBuilder();
        int bufferChars = 0;
        for (String paragraph : chapter.content().split("\n\n")) {
            int paragraphChars = WordCounter.count(paragraph);
            if (bufferChars > 0 && bufferChars + paragraphChars > options.maxChapterChars()) {
                parts.add(buffer.toString().trim());
                buffer.setLength(0);
                bufferChars = 0;
            }
            if (paragraphChars > options.maxChapterChars()) {
                for (int start = 0; start < paragraph.length(); start += options.maxChapterChars()) {
                    parts.add(paragraph.substring(start,
                            Math.min(paragraph.length(), start + options.maxChapterChars())).trim());
                }
            } else {
                buffer.append(paragraph).append("\n\n");
                bufferChars += paragraphChars;
            }
        }
        if (!buffer.toString().isBlank()) {
            parts.add(buffer.toString().trim());
        }
        warnings.add("章节「" + chapter.title() + "」超过 " + options.maxChapterChars()
                + " 字，已拆分为 " + parts.size() + " 章");
        List<RawChapter> result = new ArrayList<>();
        for (int i = 0; i < parts.size(); i++) {
            String suffix = parts.size() <= 3
                    ? new String[]{"（上）", "（中）", "（下）"}[i]
                    : "（" + (i + 1) + "）";
            result.add(new RawChapter(chapter.title() + suffix, parts.get(i)));
        }
        return result;
    }

    private record RawChapter(String title, String content) {
    }
}
