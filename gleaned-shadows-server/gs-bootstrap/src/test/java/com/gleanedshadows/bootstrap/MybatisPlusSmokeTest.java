package com.gleanedshadows.bootstrap;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class MybatisPlusSmokeTest {

    @Autowired
    private SmokeMapper smokeMapper;

    @Test
    void mapperCanQuery() {
        assertThat(smokeMapper.selectOne()).isEqualTo(1);
    }
}
