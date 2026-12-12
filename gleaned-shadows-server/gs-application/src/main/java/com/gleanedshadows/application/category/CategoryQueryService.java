package com.gleanedshadows.application.category;

import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class CategoryQueryService {

    private final CategoryRepository categoryRepository;
    private final NovelRepository novelRepository;

    public CategoryQueryService(CategoryRepository categoryRepository,
                                NovelRepository novelRepository) {
        this.categoryRepository = categoryRepository;
        this.novelRepository = novelRepository;
    }

    public List<CategoryDTO> list() {
        Map<Long, Long> counts = novelRepository.countGroupByCategory(null);
        return categoryRepository.findAll().stream()
                .map(category -> new CategoryDTO(category.id(), category.name(),
                        category.sort(), category.status(),
                        counts.getOrDefault(category.id(), 0L)))
                .toList();
    }

    /**
     * 用户端分类：仅启用分类，作品数只统计已发布。
     */
    public List<CategoryDTO> publicList() {
        Map<Long, Long> counts = novelRepository.countGroupByCategory(NovelStatus.PUBLISHED);
        return categoryRepository.findAll().stream()
                .filter(category -> category.status() == 1)
                .map(category -> new CategoryDTO(
                        category.id(), category.name(), category.sort(), category.status(),
                        counts.getOrDefault(category.id(), 0L)))
                .toList();
    }

    public record CategoryDTO(Long id, String name, int sort, int status, long novelCount) {
    }
}
