package com.gleanedshadows.application.category;

import com.gleanedshadows.domain.category.model.Category;
import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.model.NovelStatus;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;

import java.util.List;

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
        return categoryRepository.findAll().stream().map(this::toDTO).toList();
    }

    /**
     * 用户端分类：仅启用分类，作品数只统计已发布。
     */
    public List<CategoryDTO> publicList() {
        return categoryRepository.findAll().stream()
                .filter(category -> category.status() == 1)
                .map(category -> new CategoryDTO(
                        category.id(), category.name(), category.sort(), category.status(),
                        novelRepository.count(new NovelQuery(null, NovelStatus.PUBLISHED,
                                category.id(), null))))
                .toList();
    }

    private CategoryDTO toDTO(Category category) {
        return new CategoryDTO(category.id(), category.name(), category.sort(), category.status(),
                novelRepository.count(new NovelQuery(null, null, category.id(), null)));
    }

    public record CategoryDTO(Long id, String name, int sort, int status, long novelCount) {
    }
}
