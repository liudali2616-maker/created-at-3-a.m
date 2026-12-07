package com.gleanedshadows.domain.novel.service;

import java.util.List;

public record SplitResult(List<SplitChapter> chapters, List<String> warnings, int totalChars) {
}
