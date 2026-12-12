package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.ImportApplicationService;
import com.gleanedshadows.application.novel.NovelCommandService;
import com.gleanedshadows.application.novel.NovelQueryService;
import com.gleanedshadows.application.novel.command.CreateNovelCmd;
import com.gleanedshadows.application.novel.command.ImportChapterOverride;
import com.gleanedshadows.application.novel.command.ImportConfirmCmd;
import com.gleanedshadows.application.novel.command.UpdateNovelCmd;
import com.gleanedshadows.application.novel.dto.ImportConfirmResult;
import com.gleanedshadows.application.novel.dto.ImportPreviewDTO;
import com.gleanedshadows.application.novel.dto.NovelDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.result.PageResult;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.ImportChapterOverrideRequest;
import com.gleanedshadows.interfaces.admin.request.ImportConfirmRequest;
import com.gleanedshadows.interfaces.admin.request.NovelRequest;
import com.gleanedshadows.interfaces.config.StpMemberUtil;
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
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

/**
 * 小程序创作端：作品管理与文本导入，仅能操作本人作品（由创作上下文隔离）。
 */
@RestController
@RequestMapping("/api/v1/creator/novels")
public class AppCreatorNovelController {

    private final NovelCommandService novelCommandService;
    private final NovelQueryService novelQueryService;
    private final ImportApplicationService importApplicationService;

    public AppCreatorNovelController(NovelCommandService novelCommandService,
                                     NovelQueryService novelQueryService,
                                     ImportApplicationService importApplicationService) {
        this.novelCommandService = novelCommandService;
        this.novelQueryService = novelQueryService;
        this.importApplicationService = importApplicationService;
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

    @PostMapping("/import/preview")
    public Result<ImportPreviewDTO> preview(@RequestParam("file") MultipartFile file) {
        byte[] content;
        try {
            content = file.getBytes();
        } catch (IOException exception) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID, "文件读取失败，请重试", null);
        }
        return Result.ok(importApplicationService.preview(file.getOriginalFilename(), content,
                StpMemberUtil.getLoginIdAsLong()));
    }

    @PostMapping("/import/confirm")
    public Result<ImportConfirmResult> confirm(@Valid @RequestBody ImportConfirmRequest request) {
        List<ImportChapterOverride> chapters = request.chapters() == null
                ? List.of()
                : request.chapters().stream()
                        .map(item -> new ImportChapterOverride(item.tempId(), item.title(), item.included()))
                        .toList();
        return Result.ok(importApplicationService.confirm(new ImportConfirmCmd(
                request.fileKey(), request.novelId(), request.title(), request.authorName(),
                request.coverUrl(), request.summary(), request.categoryId(), request.tags(),
                request.publish(), chapters), StpMemberUtil.getLoginIdAsLong()));
    }
}
