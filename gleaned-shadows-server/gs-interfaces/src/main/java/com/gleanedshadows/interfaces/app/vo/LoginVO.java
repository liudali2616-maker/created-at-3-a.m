package com.gleanedshadows.interfaces.app.vo;

/**
 * 小程序登录成功响应视图。
 */
public record LoginVO(String token, MemberVO member) {
}
