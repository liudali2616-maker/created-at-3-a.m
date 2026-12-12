-- 创作端：作品归属成员，NULL 表示管理端管理员创建（不受作者隔离）
ALTER TABLE gs_novel
  ADD COLUMN author_member_id BIGINT NULL COMMENT '创作端作者成员ID，NULL 表示管理端创建' AFTER category_id,
  ADD KEY idx_author_member (author_member_id);
