package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.novel.NovelCommandService;
import com.gleanedshadows.application.novel.NovelQueryService;
import com.gleanedshadows.application.novel.command.CreateNovelCmd;
import com.gleanedshadows.application.novel.command.UpdateNovelCmd;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.NovelRequest;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * 管理端小说 CRUD 与上下线接口。
 */
@RestController
@RequestMapping("/admin/v1/novels")
public class AdminNovelController {

    private final NovelCommandService novelCommandService;
    private final NovelQueryService novelQueryService;

    public AdminNovelController(NovelCommandService novelCommandService,
                                NovelQueryService novelQueryService) {
        this.novelCommandService = novelCommandService;
        this.novelQueryService = novelQueryService;
    }

    @GetMapping
    public Result<PageResult<NovelDTO>> page(
            @RequestParam(defaultValue = "1") long page,
            @RequestParam(defaultValue = "10") long size,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) Long categoryId,
            @RequestParam(required = false) String status) {
        return Result.ok(novelQueryService.page(page, size, keyword, categoryId, status));
    }

    @PostMapping
    public Result<NovelDTO> create(@Valid @RequestBody NovelRequest request) {
        return Result.ok(novelCommandService.create(new CreateNovelCmd(
                request.title(), request.authorName(), request.coverUrl(), request.summary(),
                request.categoryId(), request.tags())));
    }

    @GetMapping("/{id}")
    public Result<NovelDTO> detail(@PathVariable Long id) {
        return Result.ok(novelQueryService.get(id));
    }

    @PutMapping("/{id}")
    public Result<NovelDTO> update(@PathVariable Long id, @Valid @RequestBody NovelRequest request) {
        return Result.ok(novelCommandService.update(id, new UpdateNovelCmd(
                request.title(), request.authorName(), request.coverUrl(), request.summary(),
                request.categoryId(), request.tags())));
    }

    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        novelCommandService.delete(id);
        return Result.ok();
    }

    @PostMapping("/{id}/publish")
    public Result<NovelDTO> publish(@PathVariable Long id) {
        return Result.ok(novelCommandService.publish(id));
    }

    @PostMapping("/{id}/offline")
    public Result<NovelDTO> offline(@PathVariable Long id) {
        return Result.ok(novelCommandService.offline(id));
    }
}
