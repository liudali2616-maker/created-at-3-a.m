package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ChapterCommandService;
import com.gleanedshadows.application.novel.ChapterQueryService;
import com.gleanedshadows.application.novel.command.CreateChapterCmd;
import com.gleanedshadows.application.novel.command.UpdateChapterCmd;
import com.gleanedshadows.application.novel.dto.ChapterDTO;
import com.gleanedshadows.application.novel.dto.ChapterDetailDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.ChapterOrderRequest;
import com.gleanedshadows.interfaces.admin.request.ChapterRequest;
import com.gleanedshadows.interfaces.admin.request.MoveChapterRequest;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * 小程序创作端：章节编辑、排序与上下移动。
 */
@RestController
@RequestMapping("/api/v1/creator/novels/{novelId}/chapters")
public class AppCreatorChapterController {

    private final ChapterCommandService chapterCommandService;
    private final ChapterQueryService chapterQueryService;

    public AppCreatorChapterController(ChapterCommandService chapterCommandService,
                                       ChapterQueryService chapterQueryService) {
        this.chapterCommandService = chapterCommandService;
        this.chapterQueryService = chapterQueryService;
    }

    @GetMapping
    public Result<List<ChapterDTO>> list(@PathVariable Long novelId) {
        return Result.ok(chapterQueryService.list(novelId));
    }

    @GetMapping("/{chapterId}")
    public Result<ChapterDetailDTO> detail(@PathVariable Long novelId,
                                           @PathVariable Long chapterId) {
        return Result.ok(chapterQueryService.detail(novelId, chapterId));
    }

    @PostMapping
    public Result<ChapterDetailDTO> create(@PathVariable Long novelId,
                                           @Valid @RequestBody ChapterRequest request) {
        return Result.ok(chapterCommandService.create(novelId,
                new CreateChapterCmd(request.title(), request.content(), request.volumeId())));
    }

    @PutMapping("/{chapterId}")
    public Result<ChapterDetailDTO> update(@PathVariable Long novelId,
                                           @PathVariable Long chapterId,
                                           @Valid @RequestBody ChapterRequest request) {
        return Result.ok(chapterCommandService.update(novelId, chapterId,
                new UpdateChapterCmd(request.title(), request.content(), request.volumeId())));
    }

    @DeleteMapping("/{chapterId}")
    public Result<Void> delete(@PathVariable Long novelId, @PathVariable Long chapterId) {
        chapterCommandService.delete(novelId, chapterId);
        return Result.ok();
    }

    @PutMapping("/order")
    public Result<Void> reorder(@PathVariable Long novelId,
                                @Valid @RequestBody ChapterOrderRequest request) {
        chapterCommandService.reorder(novelId, request.ids());
        return Result.ok();
    }

    @PostMapping("/{chapterId}/move")
    public Result<Void> move(@PathVariable Long novelId, @PathVariable Long chapterId,
                             @Valid @RequestBody MoveChapterRequest request) {
        chapterCommandService.move(novelId, chapterId, request.direction());
        return Result.ok();
    }
}
