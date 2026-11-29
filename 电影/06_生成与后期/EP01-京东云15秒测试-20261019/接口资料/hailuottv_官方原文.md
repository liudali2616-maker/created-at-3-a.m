# 灵境 · MiniMax 海螺系列 · 文生视频接口文档

> 版本：`v260820`  
> 提交方式：`POST`  
> 提交地址：`https://model.jdcloud.com/joycreator/openApi/submitTask`  
> Content-Type：`application/json`

## 1. 接口说明

本接口用于提交 MiniMax 海螺系列文生视频任务，当前文档覆盖以下模型：

| 模型版本 | `apiId` | 模型参数名 | 模型参数值 |
| --- | --- | --- | --- |
| MiniMax H3 | `467` | `model_name` | `MiniMax-H3` |
| Hailuo-2.3（增强版） | `460` | `model` | `MiniMax-Hailuo-2.3` |
| Hailuo-02（标准版） | `458` | `model` | `MiniMax-Hailuo-02` |

> 注意：H3 使用 `model_name`，Hailuo-02 和 Hailuo-2.3 使用 `model`，字段名不能混用。

请求成功后返回 `genTaskId`。客户端应保存该任务 ID，后续通过任务查询接口获取任务状态与结果。

## 2. 请求头

| 参数名 | 必传 | 说明 |
| --- | --- | --- |
| `Content-Type` | 是 | 固定为 `application/json` |
| `Authorization` | 是 | 填写 AppKey，格式为 `Bearer ${your_app_key}`；请妥善保管，不要泄露 |
| `x-jdcloud-request-id` | 建议 | 用于跟踪请求异常；每次请求不要重复，可使用 UUID 或雪花 ID |

## 3. 提交任务

### 3.1 MiniMax H3

#### 请求示例

```bash
curl -X POST "https://model.jdcloud.com/joycreator/openApi/submitTask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${your_app_key}" \
  -H "x-jdcloud-request-id: ${unique_request_id}" \
  -d '{
    "apiId": "467",
    "params": {
      "prompt": "电影感镜头，一名宇航员站在火星山谷中眺望远方",
      "model_name": "MiniMax-H3",
      "duration": "5",
      "resolution": "768P",
      "ratio": "16:9"
    }
  }'
```

#### `params` 参数

| 参数名 | 类型 | 必传 | 说明 |
| --- | --- | --- | --- |
| `prompt` | string | 是 | 视频描述，不能为空，最大 `7000` 字符 |
| `model_name` | string | 是 | 固定值 `MiniMax-H3`，不可修改 |
| `duration` | string | 是 | 可选 `4`、`5`、`6`、`7`、`8`、`9`、`10`、`11`、`12`、`13`、`14`、`15`，单位秒 |
| `resolution` | string | 是 | 可选 `768P`、`2K` |
| `ratio` | string | 是 | 可选 `21:9`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16` |

### 3.2 Hailuo-2.3 / Hailuo-02

#### 请求示例

根据目标模型替换 `apiId` 和 `model`：

```bash
curl -X POST "https://model.jdcloud.com/joycreator/openApi/submitTask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${your_app_key}" \
  -H "x-jdcloud-request-id: ${unique_request_id}" \
  -d '{
    "apiId": "460",
    "params": {
      "prompt": "电影感镜头，一名宇航员站在火星山谷中眺望远方",
      "model": "MiniMax-Hailuo-2.3",
      "duration": 6,
      "resolution": "1080P"
    }
  }'
```

#### `params` 参数

| 参数名 | 类型 | 必传 | 说明 |
| --- | --- | --- | --- |
| `prompt` | string | 是 | 视频生成提示词 |
| `model` | string | 是 | 必须与所选 `apiId` 对应 |
| `duration` | int | 是 | 可选 `6`、`10`，单位秒 |
| `resolution` | string | 是 | 可选 `768P`、`1080P`，并受时长约束 |

时长与分辨率约束：

| `duration` | 可用的 `resolution` |
| --- | --- |
| `6` | `768P`、`1080P` |
| `10` | 仅 `768P` |

## 4. 提交响应

| 参数名 | 类型 | 说明 |
| --- | --- | --- |
| `genTaskId` | string | 提交后返回的任务 ID，用于查询任务状态与结果 |

### 4.1 H3 响应示例

```json
{
  "requestId": "s-86e4c7ed0eff4fbf967b81f-0c47d1",
  "error": {
    "code": 19,
    "message": "invalid_api_key"
  },
  "result": {
    "result": {
      "appId": "${your_app_id}",
      "error": "INVALID_API_KEY",
      "errorParamName": "${some one param}",
      "genTaskId": "任务ID:用于查询任务状态",
      "requestId": "${your_request_id}",
      "success": true
    }
  }
}
```

> 注意：最新 H3 原始文档的响应示例同时包含 `invalid_api_key`、`INVALID_API_KEY` 和 `success: true`，状态含义互相矛盾。此处按最新文档保留其结构；实际接入时应向接口提供方确认成功判定规则，不应仅凭该示例推断。

### 4.2 Hailuo-02 / Hailuo-2.3 响应结构

旧版资料给出的业务字段位于响应顶层：

| 字段名 | 说明 |
| --- | --- | --- |
| `appId` | 应用 ID |
| `error` | 错误标识 |
| `errorParamName` | 错误参数名 |
| `genTaskId` | 用于查询任务状态的任务 ID |
| `requestId` | 请求跟踪 ID |
| `success` | 业务处理结果 |

## 5. 查询任务

两份当前采用的原始资料均说明应使用提交后返回的 `genTaskId` 查询任务状态与结果，但未提供任务查询接口的地址、请求格式、状态枚举或完整响应结构。相关信息应以独立的任务查询接口文档为准。

## 6. 接入检查清单

- `apiId`、模型字段名和模型值必须使用同一行映射，不能交叉组合。
- Hailuo-02 / Hailuo-2.3 使用 `model`；H3 使用 `model_name`。
- 各模型的 `duration`、`resolution` 和 `ratio` 必须使用对应章节中的枚举值。
- H3 的 `apiId` 固定为 `467`，`model_name` 固定为 `MiniMax-H3`，不可修改。
- `x-jdcloud-request-id` 每次请求不要重复。
- 如请求中包含图片、视频或音频类 URL，必须保证公网可访问。
- 保存提交响应中的 `genTaskId`，供任务查询使用。
- 最新 H3 响应示例存在错误字段与成功标记冲突，上线前应确认实际成功判定规则。
