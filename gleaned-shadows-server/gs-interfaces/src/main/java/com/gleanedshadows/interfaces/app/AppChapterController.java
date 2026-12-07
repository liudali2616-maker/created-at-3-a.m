package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ChapterQueryService;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/chapters")
public class AppChapterController {

    private final ChapterQueryService chapterQueryService;

    public AppChapterController(ChapterQueryService chapterQueryService) {
        this.chapterQueryService = chapterQueryService;
    }

    @GetMapping("/{id}")
    public Result<ChapterDetailDTO> detail(@PathVariable Long id) {
        return Result.ok(chapterQueryService.publicDetail(id));
    }
}
