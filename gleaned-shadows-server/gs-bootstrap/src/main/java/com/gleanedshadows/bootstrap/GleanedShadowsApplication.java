package com.gleanedshadows.bootstrap;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@EnableScheduling
@SpringBootApplication(scanBasePackages = "com.gleanedshadows")
@MapperScan({"com.gleanedshadows.infrastructure.persistence.mapper", "com.gleanedshadows.bootstrap"})
public class GleanedShadowsApplication {

    public static void main(String[] args) {
        SpringApplication.run(GleanedShadowsApplication.class, args);
    }
}
