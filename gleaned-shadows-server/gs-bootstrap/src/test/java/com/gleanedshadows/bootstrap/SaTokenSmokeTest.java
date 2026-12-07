package com.gleanedshadows.bootstrap;

import cn.dev33.satoken.SaManager;
import cn.dev33.satoken.stp.StpLogic;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class SaTokenSmokeTest {

    @Test
    void starterLoadsAndDualLogicsCanBeCreated() {
        assertThat(SaManager.getConfig()).isNotNull();
        assertThat(new StpLogic("member").getLoginType()).isEqualTo("member");
        assertThat(new StpLogic("admin").getLoginType()).isEqualTo("admin");
    }
}
