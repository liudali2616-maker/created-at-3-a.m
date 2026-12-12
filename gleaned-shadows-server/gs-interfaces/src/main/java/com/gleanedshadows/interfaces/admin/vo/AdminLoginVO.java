package com.gleanedshadows.interfaces.admin.vo;

/**
 * 管理员登录成功响应视图。
 */
public record AdminLoginVO(String token, AdminVO admin) {
}
