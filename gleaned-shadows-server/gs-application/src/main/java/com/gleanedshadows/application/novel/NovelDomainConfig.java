package com.gleanedshadows.application.novel;

import com.gleanedshadows.domain.novel.service.ChapterSplitter;
import com.gleanedshadows.domain.novel.service.DefaultChapterSplitter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class NovelDomainConfig {

    @Bean
    public ChapterSplitter chapterSplitter() {
        return new DefaultChapterSplitter();
    }
}
