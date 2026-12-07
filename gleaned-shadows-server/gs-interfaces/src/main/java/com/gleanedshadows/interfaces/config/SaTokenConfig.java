package com.gleanedshadows.interfaces.config;

import cn.dev33.satoken.context.SaHolder;
import cn.dev33.satoken.exception.NotLoginException;
import cn.dev33.satoken.interceptor.SaInterceptor;
import cn.dev33.satoken.router.SaRouter;
import com.gleanedshadows.common.exception.BizException;
import com.gleanedshadows.common.result.ErrorCode;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
public class SaTokenConfig {

    @Bean
    public WebMvcConfigurer saTokenWebMvcConfigurer() {
        return new WebMvcConfigurer() {
            @Override
            public void addInterceptors(InterceptorRegistry registry) {
                registry.addInterceptor(new SaInterceptor(handle -> {
                    SaRouter.match("/admin/**")
                            .notMatch("/admin/v1/auth/login")
                            .check(route -> {
                                if (isOptions()) {
                                    return;
                                }
                                try {
                                    StpAdminUtil.checkLogin();
                                } catch (NotLoginException exception) {
                                    if (StpMemberUtil.isLogin()) {
                                        throw new BizException(ErrorCode.FORBIDDEN,
                                                "无权访问管理端", null);
                                    }
                                    throw exception;
                                }
                            });
                    SaRouter.match("/api/v1/bookshelf/**")
                            .check(route -> {
                                if (isOptions()) {
                                    return;
                                }
                                try {
                                    StpMemberUtil.checkLogin();
                                } catch (NotLoginException exception) {
                                    if (StpAdminUtil.isLogin()) {
                                        throw new BizException(ErrorCode.FORBIDDEN,
                                                "请使用成员账号访问", null);
                                    }
                                    throw exception;
                                }
                            });
                })).addPathPatterns("/**");
            }

            private boolean isOptions() {
                return "OPTIONS".equalsIgnoreCase(SaHolder.getRequest().getMethod());
            }
        };
    }
}
