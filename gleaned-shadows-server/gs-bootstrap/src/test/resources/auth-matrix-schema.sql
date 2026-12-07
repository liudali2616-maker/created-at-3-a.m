DROP TABLE IF EXISTS gs_bookshelf;
DROP TABLE IF EXISTS gs_member;
DROP TABLE IF EXISTS gs_admin_user;

CREATE TABLE gs_admin_user (
  id            BIGINT       NOT NULL PRIMARY KEY,
  username      VARCHAR(32)  NOT NULL,
  password_hash VARCHAR(100) NOT NULL,
  nickname      VARCHAR(32)  NOT NULL DEFAULT '',
  role          VARCHAR(16)  NOT NULL DEFAULT 'ADMIN',
  status        TINYINT      NOT NULL DEFAULT 1,
  last_login_at TIMESTAMP    NULL,
  created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO gs_admin_user (id, username, password_hash, nickname, role, status)
VALUES (1, 'admin', '$2b$10$lpYip6/cnM0ffzf74sVVZeLaWTKI65QLmGbeeJt2AxhSNzF0LPJAK', '管理员', 'SUPER_ADMIN', 1);

CREATE TABLE gs_member (
  id            BIGINT       NOT NULL PRIMARY KEY,
  open_id       VARCHAR(64)  NOT NULL,
  union_id      VARCHAR(64)  NULL,
  nickname      VARCHAR(40)  NOT NULL DEFAULT '',
  avatar_url    VARCHAR(512) NOT NULL DEFAULT '',
  status        TINYINT      NOT NULL DEFAULT 1,
  last_login_at TIMESTAMP    NULL,
  created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE gs_bookshelf (
  id         BIGINT    NOT NULL PRIMARY KEY,
  member_id  BIGINT    NOT NULL,
  novel_id   BIGINT    NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
