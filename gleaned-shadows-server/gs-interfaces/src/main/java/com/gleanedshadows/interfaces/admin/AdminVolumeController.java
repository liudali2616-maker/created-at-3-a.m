package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.novel.VolumeCommandService;
import com.gleanedshadows.application.novel.VolumeQueryService;
import com.gleanedshadows.application.novel.dto.VolumeDTO;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.VolumeRequest;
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
 * 管理端卷管理接口。
 */
@RestController
@RequestMapping("/admin/v1/novels/{novelId}/volumes")
public class AdminVolumeController {

    private final VolumeCommandService volumeCommandService;
    private final VolumeQueryService volumeQueryService;

    public AdminVolumeController(VolumeCommandService volumeCommandService,
                                 VolumeQueryService volumeQueryService) {
        this.volumeCommandService = volumeCommandService;
        this.volumeQueryService = volumeQueryService;
    }

    @GetMapping
    public Result<List<VolumeDTO>> list(@PathVariable Long novelId) {
        return Result.ok(volumeQueryService.list(novelId));
    }

    @PostMapping
    public Result<VolumeDTO> create(@PathVariable Long novelId,
                                    @Valid @RequestBody VolumeRequest request) {
        return Result.ok(volumeCommandService.create(novelId, request.title()));
    }

    @PutMapping("/{volumeId}")
    public Result<VolumeDTO> rename(@PathVariable Long novelId,
                                    @PathVariable Long volumeId,
                                    @Valid @RequestBody VolumeRequest request) {
        return Result.ok(volumeCommandService.rename(novelId, volumeId, request.title()));
    }

    @DeleteMapping("/{volumeId}")
    public Result<Void> delete(@PathVariable Long novelId, @PathVariable Long volumeId) {
        volumeCommandService.delete(novelId, volumeId);
        return Result.ok();
    }
}
