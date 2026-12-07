package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.category.CategoryQueryService;
import com.gleanedshadows.common.result.Result;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/categories")
public class AppCategoryController {

    private final CategoryQueryService categoryQueryService;

    public AppCategoryController(CategoryQueryService categoryQueryService) {
        this.categoryQueryService = categoryQueryService;
    }

    @GetMapping
    public Result<List<CategoryQueryService.CategoryDTO>> list() {
        return Result.ok(categoryQueryService.publicList());
    }
}
