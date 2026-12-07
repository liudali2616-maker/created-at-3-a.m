package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ChapterQueryService;
import com.gleanedshadows.application.novel.NovelQueryService;
import com.gleanedshadows.application.novel.dto.ChapterDTO;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/novels")
public class AppNovelController {

    private final NovelQueryService novelQueryService;
    private final ChapterQueryService chapterQueryService;

    public AppNovelController(NovelQueryService novelQueryService,
                              ChapterQueryService chapterQueryService) {
        this.novelQueryService = novelQueryService;
        this.chapterQueryService = chapterQueryService;
    }

    @GetMapping
    public Result<PageResult<NovelDTO>> page(
            @RequestParam(defaultValue = "1") long page,
            @RequestParam(defaultValue = "10") long size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long categoryId,
            @RequestParam(defaultValue = "latest") String sort) {
        return Result.ok(novelQueryService.publicPage(page, size, keyword, categoryId, sort));
    }

    @GetMapping("/{id}")
    public Result<NovelDTO> detail(@PathVariable Long id) {
        return Result.ok(novelQueryService.publicGet(id));
    }

    @GetMapping("/{id}/chapters")
    public Result<List<ChapterDTO>> chapters(@PathVariable Long id) {
        return Result.ok(chapterQueryService.publicList(id));
    }
}
