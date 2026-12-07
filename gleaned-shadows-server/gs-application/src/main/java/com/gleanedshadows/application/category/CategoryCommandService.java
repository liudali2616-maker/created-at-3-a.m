package com.gleanedshadows.application.category;

import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import com.gleanedshadows.common.util.Ids;
import com.gleanedshadows.common.util.TextUtils;
import com.gleanedshadows.domain.category.model.Category;
import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.domain.novel.model.NovelQuery;
import com.gleanedshadows.domain.novel.repository.NovelRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CategoryCommandService {

    private final CategoryRepository categoryRepository;
    private final NovelRepository novelRepository;

    public CategoryCommandService(CategoryRepository categoryRepository,
                                  NovelRepository novelRepository) {
        this.categoryRepository = categoryRepository;
        this.novelRepository = novelRepository;
    }

    @Transactional
    public CategoryQueryService.CategoryDTO create(String name, Integer sort, Integer status) {
        String safeName = validateName(name, null);
        Category category = new Category(Ids.nextId(), safeName,
                sort == null ? 0 : sort, normalizeStatus(status));
        categoryRepository.insert(category);
        return toDTO(category);
    }

    @Transactional
    public CategoryQueryService.CategoryDTO update(Long id, String name, Integer sort,
                                                   Integer status) {
        Category category = getOrThrow(id);
        String safeName = validateName(name, id);
        Category updated = new Category(category.id(), safeName,
                sort == null ? category.sort() : sort,
                status == null ? category.status() : normalizeStatus(status));
        if (!categoryRepository.update(updated)) {
            throw new BizException(ErrorCode.CONFLICT, "分类已被修改，请刷新后重试", null);
        }
        return toDTO(updated);
    }

    @Transactional
    public CategoryQueryService.CategoryDTO changeStatus(Long id, int status) {
        Category category = getOrThrow(id);
        Category updated = new Category(category.id(), category.name(), category.sort(),
                normalizeStatus(status));
        categoryRepository.update(updated);
        return toDTO(updated);
    }

    @Transactional
    public void delete(Long id) {
        getOrThrow(id);
        long novelCount = novelRepository.count(new NovelQuery(null, null, id, null));
        if (novelCount > 0) {
            throw new BizException(ErrorCode.CONFLICT,
                    "该分类下仍有 " + novelCount + " 本小说，请先调整分类或停用分类", null);
        }
        categoryRepository.deleteById(id);
    }

    private Category getOrThrow(Long id) {
        return categoryRepository.findById(id)
                .orElseThrow(() -> new BizException(ErrorCode.NOT_FOUND, "分类不存在", null));
    }

    private String validateName(String name, Long excludeId) {
        String safeName = TextUtils.trimToEmpty(name);
        if (safeName.isEmpty() || safeName.length() > 20) {
            throw new BizException(ErrorCode.BAD_REQUEST, "分类名称不能为空且不超过 20 字", null);
        }
        if (categoryRepository.existsByName(safeName, excludeId)) {
            throw new BizException(ErrorCode.CONFLICT, "分类名称已存在", null);
        }
        return safeName;
    }

    private int normalizeStatus(Integer status) {
        if (status == null) {
            return 1;
        }
        if (status != 0 && status != 1) {
            throw new BizException(ErrorCode.BAD_REQUEST, "状态仅支持 0 或 1", null);
        }
        return status;
    }

    private CategoryQueryService.CategoryDTO toDTO(Category category) {
        return new CategoryQueryService.CategoryDTO(category.id(), category.name(),
                category.sort(), category.status(),
                novelRepository.count(new NovelQuery(null, null, category.id(), null)));
    }
}
