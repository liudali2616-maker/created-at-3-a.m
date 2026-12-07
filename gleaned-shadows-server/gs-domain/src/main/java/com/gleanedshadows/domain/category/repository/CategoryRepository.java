package com.gleanedshadows.domain.category.repository;

import com.gleanedshadows.domain.category.model.Category;

import java.util.List;
import java.util.Optional;

public interface CategoryRepository {

    Optional<Category> findById(Long id);

    List<Category> findAll();

    void insert(Category category);

    boolean update(Category category);

    void deleteById(Long id);

    boolean existsByName(String name, Long excludeId);
}
