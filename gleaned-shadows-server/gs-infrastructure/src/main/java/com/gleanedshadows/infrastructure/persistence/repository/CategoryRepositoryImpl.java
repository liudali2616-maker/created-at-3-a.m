package com.gleanedshadows.infrastructure.persistence.repository;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.gleanedshadows.domain.category.model.Category;
import com.gleanedshadows.domain.category.repository.CategoryRepository;
import com.gleanedshadows.infrastructure.persistence.converter.CategoryConverter;
import com.gleanedshadows.infrastructure.persistence.entity.CategoryDO;
import com.gleanedshadows.infrastructure.persistence.mapper.CategoryMapper;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public class CategoryRepositoryImpl implements CategoryRepository {

    private final CategoryMapper categoryMapper;

    public CategoryRepositoryImpl(CategoryMapper categoryMapper) {
        this.categoryMapper = categoryMapper;
    }

    @Override
    public Optional<Category> findById(Long id) {
        return Optional.ofNullable(categoryMapper.selectById(id))
                .map(CategoryConverter::toDomain);
    }

    @Override
    public List<Category> findAll() {
        return categoryMapper.selectList(Wrappers.<CategoryDO>lambdaQuery()
                        .orderByAsc(CategoryDO::getSort)
                        .orderByAsc(CategoryDO::getId))
                .stream()
                .map(CategoryConverter::toDomain)
                .toList();
    }

    @Override
    public void insert(Category category) {
        categoryMapper.insert(CategoryConverter.toDO(category));
    }

    @Override
    public boolean update(Category category) {
        return categoryMapper.updateById(CategoryConverter.toDO(category)) > 0;
    }

    @Override
    public void deleteById(Long id) {
        categoryMapper.deleteById(id);
    }

    @Override
    public boolean existsByName(String name, Long excludeId) {
        return categoryMapper.selectCount(Wrappers.<CategoryDO>lambdaQuery()
                .eq(CategoryDO::getName, name)
                .ne(excludeId != null, CategoryDO::getId, excludeId)) > 0;
    }
}
