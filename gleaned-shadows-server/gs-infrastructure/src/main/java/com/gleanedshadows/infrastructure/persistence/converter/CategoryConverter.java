package com.gleanedshadows.infrastructure.persistence.converter;

import com.gleanedshadows.domain.category.model.Category;
import com.gleanedshadows.infrastructure.persistence.entity.CategoryDO;

public final class CategoryConverter {

    private CategoryConverter() {
    }

    public static Category toDomain(CategoryDO record) {
        return new Category(record.getId(), record.getName(),
                record.getSort() == null ? 0 : record.getSort(),
                record.getStatus() == null ? 0 : record.getStatus());
    }

    public static CategoryDO toDO(Category category) {
        CategoryDO record = new CategoryDO();
        record.setId(category.id());
        record.setName(category.name());
        record.setSort(category.sort());
        record.setStatus(category.status());
        return record;
    }
}
