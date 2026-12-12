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
                registry.addInterceptor(new CreatorContextInterceptor()).addPathPatterns("/**");
                registry.addInterceptor(new SaInterceptor(handle -> {
                    SaRouter.match("/admin/**")
                            .notMatch("/admin/v1/auth/login", "/admin/v1/auth/creator-login")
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
                                checkCreatorScope();
                            });
                    SaRouter.match("/api/v1/bookshelf/**")
                            .check(route -> {
                                if (isOptions()) {
                                    return;
                                }
                                checkMemberLogin();
                            });
                    SaRouter.match("/api/v1/creator/**")
                            .check(route -> {
                                if (isOptions()) {
                                    return;
                                }
                                checkMemberLogin();
                            });
                })).addPathPatterns("/**");
            }

            private void checkMemberLogin() {
                try {
                    StpMemberUtil.checkLogin();
                } catch (NotLoginException exception) {
                    if (StpAdminUtil.isLogin()) {
                        throw new BizException(ErrorCode.FORBIDDEN, "请使用成员账号访问", null);
                    }
                    throw exception;
                }
            }

            /**
             * 创作端只开放作品、章节、卷、导入与分类只读，其余管理功能一律拒绝。
             */
            private void checkCreatorScope() {
                if (!StpAdminUtil.isCreator()) {
                    return;
                }
                String path = SaHolder.getRequest().getRequestPath();
                String method = SaHolder.getRequest().getMethod();
                boolean categoryWrite = path.startsWith("/admin/v1/categories")
                        && !"GET".equalsIgnoreCase(method);
                if (path.startsWith("/admin/v1/stats")
                        || path.startsWith("/admin/v1/members")
                        || path.startsWith("/admin/v1/admin-users")
                        || categoryWrite) {
                    throw new BizException(ErrorCode.FORBIDDEN, "创作端无权执行该操作", null);
                }
            }

            private boolean isOptions() {
                return "OPTIONS".equalsIgnoreCase(SaHolder.getRequest().getMethod());
            }
        };
    }
}
