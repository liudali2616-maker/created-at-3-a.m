-- 管理员
CREATE TABLE gs_admin_user (
  id            BIGINT       NOT NULL COMMENT '雪花ID',
  username      VARCHAR(32)  NOT NULL COMMENT '登录名',
  password_hash VARCHAR(100) NOT NULL COMMENT 'BCrypt',
  nickname      VARCHAR(32)  NOT NULL DEFAULT '',
  role          VARCHAR(16)  NOT NULL DEFAULT 'ADMIN' COMMENT 'ADMIN/SUPER_ADMIN',
  status        TINYINT      NOT NULL DEFAULT 1 COMMENT '1正常 0禁用',
  last_login_at DATETIME     NULL,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='管理员';

-- 小程序成员
CREATE TABLE gs_member (
  id            BIGINT       NOT NULL,
  open_id       VARCHAR(64)  NOT NULL,
  union_id      VARCHAR(64)  NULL,
  nickname      VARCHAR(40)  NOT NULL DEFAULT '',
  avatar_url    VARCHAR(512) NOT NULL DEFAULT '',
  status        TINYINT      NOT NULL DEFAULT 1 COMMENT '1正常 0禁用',
  last_login_at DATETIME     NULL,
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_open_id (open_id),
  KEY idx_union_id (union_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='成员';

-- 分类
CREATE TABLE gs_category (
  id         BIGINT      NOT NULL,
  name       VARCHAR(20) NOT NULL,
  sort       INT         NOT NULL DEFAULT 0,
  status     TINYINT     NOT NULL DEFAULT 1 COMMENT '1启用 0停用',
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='分类';

-- 小说
CREATE TABLE gs_novel (
  id                   BIGINT       NOT NULL,
  title                VARCHAR(80)  NOT NULL,
  author_name          VARCHAR(40)  NOT NULL,
  cover_url            VARCHAR(512) NOT NULL DEFAULT '',
  summary              VARCHAR(1200) NOT NULL DEFAULT '',
  category_id          BIGINT       NOT NULL,
  tags                 VARCHAR(200) NOT NULL DEFAULT '' COMMENT 'JSON数组',
  status               VARCHAR(16)  NOT NULL DEFAULT 'DRAFT' COMMENT 'DRAFT/PUBLISHED/OFFLINE',
  word_count           INT          NOT NULL DEFAULT 0,
  chapter_count        INT          NOT NULL DEFAULT 0,
  view_count           BIGINT       NOT NULL DEFAULT 0,
  bookshelf_count      INT          NOT NULL DEFAULT 0,
  latest_chapter_id    BIGINT       NULL,
  latest_chapter_seq   INT          NULL,
  latest_chapter_title VARCHAR(120) NULL,
  published_at         DATETIME     NULL,
  version              INT          NOT NULL DEFAULT 0 COMMENT '乐观锁',
  deleted              TINYINT      NOT NULL DEFAULT 0,
  created_at           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_status_published (status, published_at),
  KEY idx_category_status (category_id, status),
  KEY idx_updated (updated_at),
  FULLTEXT KEY ft_search (title, author_name, summary) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='小说';

-- 章节元数据
CREATE TABLE gs_chapter (
  id         BIGINT       NOT NULL,
  novel_id   BIGINT       NOT NULL,
  seq        INT          NOT NULL COMMENT '小说内连续序号',
  title      VARCHAR(120) NOT NULL,
  word_count INT          NOT NULL DEFAULT 0,
  status     VARCHAR(16)  NOT NULL DEFAULT 'PUBLISHED',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_novel_seq (novel_id, seq),
  KEY idx_novel (novel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='章节';

-- 章节正文
CREATE TABLE gs_chapter_content (
  chapter_id BIGINT      NOT NULL,
  novel_id   BIGINT      NOT NULL,
  content    MEDIUMTEXT  NOT NULL,
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (chapter_id),
  KEY idx_novel (novel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='章节正文';

-- 书架
CREATE TABLE gs_bookshelf (
  id         BIGINT   NOT NULL,
  member_id  BIGINT   NOT NULL,
  novel_id   BIGINT   NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_member_novel (member_id, novel_id),
  KEY idx_novel (novel_id),
  KEY idx_member_updated (member_id, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='书架';

-- 阅读进度
CREATE TABLE gs_reading_progress (
  id          BIGINT   NOT NULL,
  member_id   BIGINT   NOT NULL,
  novel_id    BIGINT   NOT NULL,
  chapter_id  BIGINT   NOT NULL,
  chapter_seq INT      NOT NULL,
  percent     SMALLINT NOT NULL DEFAULT 0 COMMENT '0-1000',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_member_novel (member_id, novel_id),
  KEY idx_member_updated (member_id, updated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='阅读进度';

-- 导入记录（同步执行，留痕与幂等）
CREATE TABLE gs_import_task (
  id             BIGINT       NOT NULL,
  novel_id       BIGINT       NULL,
  file_key       VARCHAR(255) NOT NULL,
  file_name      VARCHAR(255) NOT NULL,
  file_size      BIGINT       NOT NULL,
  encoding       VARCHAR(20)  NOT NULL DEFAULT '',
  status         VARCHAR(16)  NOT NULL COMMENT 'PARSED/SUCCESS/FAILED',
  total_chapters INT          NOT NULL DEFAULT 0,
  error_msg      VARCHAR(500) NOT NULL DEFAULT '',
  created_by     BIGINT       NOT NULL,
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at    DATETIME     NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_file_key (file_key),
  KEY idx_novel (novel_id),
  KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='导入任务';
