package com.gleanedshadows.infrastructure.storage;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * S3 客户端装配回归：Endpoint + path-style 组合不能重复配置。
 */
class S3FileStorageTest {

    @Test
    void constructsWithEndpointAndPathStyle() {
        S3FileStorage storage = new S3FileStorage(
                "http://localhost:9000", "us-east-1", "gs-imports", "access-key", "secret-key");
        assertThat(storage).isNotNull();
    }
}
