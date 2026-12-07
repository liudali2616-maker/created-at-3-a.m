package com.gleanedshadows.domain.novel.service;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class WordCounterTest {

    @Test
    void countsCharactersWithoutWhitespace() {
        assertThat(WordCounter.count("你 好\n世 界\t！")).isEqualTo(5);
        assertThat(WordCounter.count("  ")).isZero();
        assertThat(WordCounter.count(null)).isZero();
        assertThat(WordCounter.count("Hello 世界")).isEqualTo(7);
    }
}
