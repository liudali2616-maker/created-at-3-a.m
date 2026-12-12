package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ChapterQueryService;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.config.PublicApiCache;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.type.TypeReference;

import java.time.Duration;

@RestController
@RequestMapping("/api/v1/chapters")
public class AppChapterController {

    private static final TypeReference<ChapterDetailDTO> CHAPTER_DETAIL_TYPE = new TypeReference<>() {
    };
    private static final Duration DETAIL_TTL = Duration.ofMinutes(10);

    private final ChapterQueryService chapterQueryService;
    private final PublicApiCache publicApiCache;

    public AppChapterController(ChapterQueryService chapterQueryService, PublicApiCache publicApiCache) {
        this.chapterQueryService = chapterQueryService;
        this.publicApiCache = publicApiCache;
    }

    /**
     * 正文命中缓存时不再查库，但阅读量仍需逐次累加（Redis 计数，定时回写）。
     */
    @GetMapping("/{id}")
    public Result<ChapterDetailDTO> detail(@PathVariable Long id) {
        ChapterDetailDTO detail = publicApiCache.getOrLoad("chapter:" + id, DETAIL_TTL,
                CHAPTER_DETAIL_TYPE, () -> chapterQueryService.publicDetail(id));
        chapterQueryService.incrementView(detail.novelId());
        return Result.ok(detail);
    }
}
