package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ChapterQueryService;
import com.gleanedshadows.application.novel.NovelQueryService;
import com.gleanedshadows.application.novel.VolumeQueryService;
import com.gleanedshadows.application.novel.dto.ChapterDTO;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.application.novel.dto.VolumeDTO;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.config.PublicApiCache;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.type.TypeReference;

import java.time.Duration;
import java.util.List;

@RestController
@RequestMapping("/api/v1/novels")
public class AppNovelController {

    private static final TypeReference<PageResult<NovelDTO>> NOVEL_PAGE_TYPE = new TypeReference<>() {
    };
    private static final TypeReference<NovelDTO> NOVEL_TYPE = new TypeReference<>() {
    };
    private static final TypeReference<List<ChapterDTO>> CHAPTER_LIST_TYPE = new TypeReference<>() {
    };
    private static final TypeReference<List<VolumeDTO>> VOLUME_LIST_TYPE = new TypeReference<>() {
    };

    private static final Duration PAGE_TTL = Duration.ofSeconds(60);
    private static final Duration DETAIL_TTL = Duration.ofMinutes(5);

    private final NovelQueryService novelQueryService;
    private final ChapterQueryService chapterQueryService;
    private final VolumeQueryService volumeQueryService;
    private final PublicApiCache publicApiCache;

    public AppNovelController(NovelQueryService novelQueryService,
                              ChapterQueryService chapterQueryService,
                              VolumeQueryService volumeQueryService,
                              PublicApiCache publicApiCache) {
        this.novelQueryService = novelQueryService;
        this.chapterQueryService = chapterQueryService;
        this.volumeQueryService = volumeQueryService;
        this.publicApiCache = publicApiCache;
    }

    @GetMapping
    public Result<PageResult<NovelDTO>> page(
            @RequestParam(defaultValue = "1") long page,
            @RequestParam(defaultValue = "10") long size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long categoryId,
            @RequestParam(defaultValue = "latest") String sort) {
        String key = "novel:page:" + page + ":" + size + ":"
                + (keyword == null ? "" : keyword.trim()) + ":"
                + (categoryId == null ? "0" : categoryId) + ":" + sort;
        PageResult<NovelDTO> data = publicApiCache.getOrLoad(key, PAGE_TTL, NOVEL_PAGE_TYPE,
                () -> novelQueryService.publicPage(page, size, keyword, categoryId, sort));
        return Result.ok(data);
    }

    @GetMapping("/{id}")
    public Result<NovelDTO> detail(@PathVariable Long id) {
        NovelDTO data = publicApiCache.getOrLoad("novel:" + id, DETAIL_TTL, NOVEL_TYPE,
                () -> novelQueryService.publicGet(id));
        return Result.ok(data);
    }

    @GetMapping("/{id}/chapters")
    public Result<List<ChapterDTO>> chapters(@PathVariable Long id) {
        List<ChapterDTO> data = publicApiCache.getOrLoad("chapters:" + id, DETAIL_TTL, CHAPTER_LIST_TYPE,
                () -> chapterQueryService.publicList(id));
        return Result.ok(data);
    }

    /**
     * 目录页卷列表；无卷作品返回空数组，前端回退为平铺目录。
     */
    @GetMapping("/{id}/volumes")
    public Result<List<VolumeDTO>> volumes(@PathVariable Long id) {
        List<VolumeDTO> data = publicApiCache.getOrLoad("volumes:" + id, DETAIL_TTL, VOLUME_LIST_TYPE,
                () -> volumeQueryService.publicList(id));
        return Result.ok(data);
    }
}
