# API 说明（一期）

- 开发地址：`http://localhost:9200`
- 生产同域：`https://3am.liudali.icu/api/v1/**`、`https://3am.liudali.icu/admin/v1/**`
- 认证：`Authorization: Bearer <token>`（Sa-Token，成员与管理员为两套会话）
- ID：所有 `id` / `xxxId` 字段为 **字符串**（雪花 ID 防止 JS 精度丢失）
- 统一响应：`{ "code": 0, "message": "ok", "data": ..., "traceId": "..." }`
- 分页响应：`data = { page, size, total, pages, records[] }`

## 1. 用户端（/api/v1）

| 方法 | 路径 | 登录 | 说明 |
|---|---|---|---|
| GET | `/api/v1/home` | 否 | 首页聚合：categories / featured / latest / hot |
| GET | `/api/v1/categories` | 否 | 启用分类及已发布作品数 |
| GET | `/api/v1/novels` | 否 | 已发布作品分页；参数 `page`、`size`、`keyword`、`categoryId`、`sort=latest\|hot` |
| GET | `/api/v1/novels/{id}` | 否 | 已发布作品详情，未发布返回 404 |
| GET | `/api/v1/novels/{id}/chapters` | 否 | 目录（仅已发布作品） |
| GET | `/api/v1/chapters/{id}` | 否 | 章节正文（所属作品必须已发布） |
| POST | `/api/v1/auth/wechat/login` | 否 | 微信登录，body `{ "code": "..." }`；`gs.wechat.mock=true` 时使用 mock openid，否则调用 jscode2session，返回 `{ token, member }` |
| POST | `/api/v1/auth/logout` | 是 | 退出成员登录 |
| GET | `/api/v1/auth/me` | 是 | 当前成员资料 |
| GET | `/api/v1/bookshelf` | 是 | 书架列表（含作品、最近章节、进度百分比） |
| GET | `/api/v1/bookshelf/{novelId}/status` | 是 | 是否已在书架 `{ inShelf: boolean }` |
| POST | `/api/v1/bookshelf/{novelId}` | 是 | 加入书架（幂等） |
| DELETE | `/api/v1/bookshelf/{novelId}` | 是 | 移出书架 |
| POST | `/api/v1/bookshelf/progress` | 是 | 上报进度，body `{ "novelId": "...", "chapterId": "..." }`；按章节序号计算百分比 |

## 2. 管理端（/admin/v1，除登录外均需管理员 token）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/admin/v1/auth/login` | body `{ username, password }`，返回 `{ token, admin }` |
| POST | `/admin/v1/auth/logout` | 退出 |
| GET | `/admin/v1/auth/me` | 当前管理员 |
| GET | `/admin/v1/novels` | 分页；参数 `page`、`size`、`keyword`、`categoryId`、`status` |
| POST | `/admin/v1/novels` | 新建作品 |
| GET | `/admin/v1/novels/{id}` | 详情 |
| PUT | `/admin/v1/novels/{id}` | 更新元信息（标题/作者/封面/简介/分类/标签） |
| DELETE | `/admin/v1/novels/{id}` | 删除（仅草稿） |
| POST | `/admin/v1/novels/{id}/publish` | 发布（至少 1 章） |
| POST | `/admin/v1/novels/{id}/offline` | 下线 |
| GET | `/admin/v1/novels/{novelId}/chapters` | 目录 |
| POST | `/admin/v1/novels/{novelId}/chapters` | 新增章节 `{ title, content }` |
| GET | `/admin/v1/novels/{novelId}/chapters/{chapterId}` | 章节详情（含正文） |
| PUT | `/admin/v1/novels/{novelId}/chapters/{chapterId}` | 更新章节 |
| DELETE | `/admin/v1/novels/{novelId}/chapters/{chapterId}` | 删除章节 |
| POST | `/admin/v1/novels/{novelId}/chapters/{chapterId}/move` | 上移/下移，body `{ "direction": "up" }` |
| POST | `/admin/v1/novels/import/preview` | multipart `file`，TXT/MD ≤20MB，返回 `fileKey/chapters[]` |
| POST | `/admin/v1/novels/import/confirm` | 确认导入：`fileKey`、元信息、`chapters[]`（`tempId/title/included`）、`publish` |
| GET | `/admin/v1/categories` | 分类列表 |
| POST | `/admin/v1/categories` | 新建分类 `{ name, sort }` |
| PUT | `/admin/v1/categories/{id}` | 编辑分类 |
| POST | `/admin/v1/categories/{id}/status` | 启用/停用 `{ status }` |
| DELETE | `/admin/v1/categories/{id}` | 删除（有作品时 409） |
| GET | `/admin/v1/stats/overview` | 概览指标 |
| GET | `/admin/v1/members` | 成员分页 |

## 3. 错误码

| code | HTTP | 含义 |
|---|---|---|
| 0 | 200 | 成功 |
| 40001 | 400 | 参数校验失败 / 请求体格式错误 |
| 40101 | 401 | 成员未登录 |
| 40102 | 401 | 管理员未登录 |
| 40301 | 403 | 无权限（成员 token 调管理端、管理员 token 调成员接口） |
| 40401 | 404 | 资源不存在 |
| 40901 | 409 | 状态冲突或重复操作 |
| 60001 | 404 | 小说未发布或已下线 |
| 60002 | 400 | 文件解析失败 |
| 60003 | 400 | 文件类型或大小不合法 |
| 60004 | 409 | 导入任务重复确认 |
| 50000 | 500 | 系统异常 |

## 4. 鉴权矩阵（已实测）

| 调用方 | 目标 | 结果 |
|---|---|---|
| 无 token | `/admin/v1/**` | 401 |
| 成员 token | `/admin/v1/**` | 403 |
| 管理员 token | `/api/v1/bookshelf/**`、`/auth/me` | 403 |
| 正确 token | 对应端接口 | 200 |
