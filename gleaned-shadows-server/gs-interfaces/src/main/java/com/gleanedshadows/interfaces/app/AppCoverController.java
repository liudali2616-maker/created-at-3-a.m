package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.novel.CoverApplicationService;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.app.vo.CoverUploadVO;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.time.Duration;

/**
 * 封面图片：创作端上传，读接口公开（图书列表与详情都要展示）。
 */
@RestController
public class AppCoverController {

    private final CoverApplicationService coverApplicationService;

    public AppCoverController(CoverApplicationService coverApplicationService) {
        this.coverApplicationService = coverApplicationService;
    }

    @PostMapping("/api/v1/creator/covers")
    public Result<CoverUploadVO> upload(@RequestParam("file") MultipartFile file) {
        byte[] content;
        try {
            content = file.getBytes();
        } catch (IOException exception) {
            throw new BizException(ErrorCode.BAD_REQUEST, "图片读取失败，请重试", null);
        }
        return Result.ok(new CoverUploadVO(coverApplicationService.upload(content)));
    }

    @GetMapping("/api/v1/covers/{name}")
    public ResponseEntity<byte[]> get(@PathVariable String name) {
        CoverApplicationService.CoverFile file = coverApplicationService.load(name);
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(file.contentType()))
                .cacheControl(CacheControl.maxAge(Duration.ofDays(365)).cachePublic().immutable())
                .body(file.content());
    }
}
