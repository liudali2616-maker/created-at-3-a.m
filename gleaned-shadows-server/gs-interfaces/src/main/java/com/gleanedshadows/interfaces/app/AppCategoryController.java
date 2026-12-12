package com.gleanedshadows.interfaces.app;

import com.gleanedshadows.application.category.CategoryQueryService;
import com.gleanedshadows.common.result.Result;
import com.gleanedshadows.interfaces.config.PublicApiCache;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import tools.jackson.core.type.TypeReference;

import java.time.Duration;
import java.util.List;

@RestController
@RequestMapping("/api/v1/categories")
public class AppCategoryController {

    private static final TypeReference<List<CategoryQueryService.CategoryDTO>> CATEGORY_LIST_TYPE =
            new TypeReference<>() {
            };
    private static final Duration LIST_TTL = Duration.ofMinutes(30);

    private final CategoryQueryService categoryQueryService;
    private final PublicApiCache publicApiCache;

    public AppCategoryController(CategoryQueryService categoryQueryService, PublicApiCache publicApiCache) {
        this.categoryQueryService = categoryQueryService;
        this.publicApiCache = publicApiCache;
    }

    @GetMapping
    public Result<List<CategoryQueryService.CategoryDTO>> list() {
        List<CategoryQueryService.CategoryDTO> data = publicApiCache.getOrLoad("categories", LIST_TTL,
                CATEGORY_LIST_TYPE, () -> categoryQueryService.publicList());
        return Result.ok(data);
    }
}
