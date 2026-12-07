-- 初始密码：Admin@123456，生产环境上线前必须修改
INSERT INTO gs_admin_user (id, username, password_hash, nickname, role, status)
VALUES (1, 'admin', '$2b$10$lpYip6/cnM0ffzf74sVVZeLaWTKI65QLmGbeeJt2AxhSNzF0LPJAK', '管理员', 'SUPER_ADMIN', 1);
