package com.gleanedshadows.domain.category.model;

public record Category(Long id, String name, int sort, int status) {

    public boolean isEnabled() {
        return status == 1;
    }
}
