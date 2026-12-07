package com.gleanedshadows.interfaces.admin;

import com.gleanedshadows.application.category.CategoryCommandService;
import com.gleanedshadows.application.category.CategoryQueryService;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.admin.request.CategoryRequest;
import com.gleanedshadows.interfaces.admin.request.StatusRequest;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/admin/v1/categories")
public class AdminCategoryController {

    private final CategoryQueryService categoryQueryService;
    private final CategoryCommandService categoryCommandService;

    public AdminCategoryController(CategoryQueryService categoryQueryService,
                                   CategoryCommandService categoryCommandService) {
        this.categoryQueryService = categoryQueryService;
        this.categoryCommandService = categoryCommandService;
    }

    @GetMapping
    public Result<List<CategoryQueryService.CategoryDTO>> list() {
        return Result.ok(categoryQueryService.list());
    }

    @PostMapping
    public Result<CategoryQueryService.CategoryDTO> create(@RequestBody CategoryRequest request) {
        return Result.ok(categoryCommandService.create(request.name(), request.sort(),
                request.status()));
    }

    @PutMapping("/{id}")
    public Result<CategoryQueryService.CategoryDTO> update(@PathVariable Long id,
                                                           @RequestBody CategoryRequest request) {
        return Result.ok(categoryCommandService.update(id, request.name(), request.sort(),
                request.status()));
    }

    @PostMapping("/{id}/status")
    public Result<CategoryQueryService.CategoryDTO> changeStatus(@PathVariable Long id,
                                                                 @RequestBody StatusRequest request) {
        if (request.status() == null) {
            throw new BizException(ErrorCode.BAD_REQUEST, "status 不能为空", null);
        }
        return Result.ok(categoryCommandService.changeStatus(id, request.status()));
    }

    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        categoryCommandService.delete(id);
        return Result.ok();
    }
}
