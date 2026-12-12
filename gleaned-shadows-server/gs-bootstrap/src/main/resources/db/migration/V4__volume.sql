-- 卷：小说下的有序分组，章节可归属某卷，也可不归属（兼容无卷结构）
CREATE TABLE gs_volume (
  id         BIGINT      NOT NULL,
  novel_id   BIGINT      NOT NULL,
  seq        INT         NOT NULL COMMENT '小说内连续序号',
  title      VARCHAR(60) NOT NULL,
  created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_novel_seq (novel_id, seq),
  KEY idx_novel (novel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='卷';

ALTER TABLE gs_chapter
  ADD COLUMN volume_id BIGINT NULL COMMENT '所属卷，NULL 表示未分卷',
  ADD KEY idx_volume (volume_id);
