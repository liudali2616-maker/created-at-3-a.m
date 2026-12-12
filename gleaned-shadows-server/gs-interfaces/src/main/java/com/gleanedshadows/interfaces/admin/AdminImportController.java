package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.novel.ImportApplicationService;
import com.gleanedshadows.application.novel.command.ImportChapterOverride;
import com.gleanedshadows.application.novel.command.ImportConfirmCmd;
import com.gleanedshadows.application.novel.dto.ImportConfirmResult;
import com.gleanedshadows.application.novel.dto.ImportPreviewDTO;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.ImportChapterOverrideRequest;
import com.gleanedshadows.interfaces.admin.request.ImportConfirmRequest;
import com.gleanedshadows.interfaces.config.StpAdminUtil;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

/**
 * 管理端小说文件导入接口（上传预览与确认入库）。
 */
@RestController
@RequestMapping("/admin/v1/novels/import")
public class AdminImportController {

    private final ImportApplicationService importApplicationService;

    public AdminImportController(ImportApplicationService importApplicationService) {
        this.importApplicationService = importApplicationService;
    }

    @PostMapping("/preview")
    public Result<ImportPreviewDTO> preview(@RequestParam("file") MultipartFile file) {
        byte[] content;
        try {
            content = file.getBytes();
        } catch (IOException exception) {
            throw new BizException(ErrorCode.IMPORT_FILE_INVALID, "文件读取失败，请重试", null);
        }
        long adminId = StpAdminUtil.getLoginIdAsLong();
        return Result.ok(importApplicationService.preview(file.getOriginalFilename(), content, adminId));
    }

    @PostMapping("/confirm")
    public Result<ImportConfirmResult> confirm(@Valid @RequestBody ImportConfirmRequest request) {
        List<ImportChapterOverride> chapters = request.chapters() == null
                ? List.of()
                : request.chapters().stream()
                        .map(this::toCommand)
                        .toList();
        long adminId = StpAdminUtil.getLoginIdAsLong();
        return Result.ok(importApplicationService.confirm(new ImportConfirmCmd(
                request.fileKey(), request.novelId(), request.title(), request.authorName(),
                request.coverUrl(), request.summary(), request.categoryId(), request.tags(),
                request.publish(), chapters), adminId));
    }

    private ImportChapterOverride toCommand(ImportChapterOverrideRequest request) {
        return new ImportChapterOverride(request.tempId(), request.title(), request.included());
    }
}
