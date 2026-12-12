package com.gleanedshadows.interfaces.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * 注册公开缓存失效拦截器（全环境生效，独立于开发期 CORS 配置）。
 */
@Configuration
public class PublicCacheWebConfig implements WebMvcConfigurer {

    private final PublicCacheInterceptor publicCacheInterceptor;

    public PublicCacheWebConfig(PublicCacheInterceptor publicCacheInterceptor) {
        this.publicCacheInterceptor = publicCacheInterceptor;
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(publicCacheInterceptor).addPathPatterns("/**");
    }
}
