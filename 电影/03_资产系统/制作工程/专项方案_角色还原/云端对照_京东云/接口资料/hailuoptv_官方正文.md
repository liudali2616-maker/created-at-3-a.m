# 灵境 · MiniMax 海螺系列 · 图生视频接口文档

> 版本：`v260820`  
> 提交方式：`POST`  
> 提交地址：`https://model.jdcloud.com/joycreator/openApi/submitTask`  
> Content-Type：`application/json`

## 1. 接口说明

本接口用于提交 MiniMax 海螺系列图生视频任务，当前文档覆盖以下模型：

| 模型版本 | `apiId` | 模型参数 | 首帧字段 | 尾帧字段 |
| --- | --- | --- | --- | --- |
| MiniMax H3 | `468` | `model_name: MiniMax-H3` | `image` | `image_tail`（可选） |
| Hailuo-2.3-Fast | `462` | `model: MiniMax-Hailuo-2.3-Fast` | `first_frame_image` | 不支持 |
| Hailuo-2.3 | `461` | `model: MiniMax-Hailuo-2.3` | `first_frame_image` | 不支持 |
| Hailuo-02 | `457` | `model: MiniMax-Hailuo-02` | `first_frame_image` | `last_frame_image`（可选） |

> 注意：H3 与其他海螺模型使用不同的模型及图片字段名，不能混用。

MiniMax H3 支持首帧生成和首尾帧生成。请求成功后返回 `genTaskId`，客户端应保存该任务 ID，后续通过任务查询接口获取任务状态与结果。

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
    "apiId": "468",
    "params": {
      "image": "https://example.com/first-frame.jpg",
      "image_tail": "https://example.com/last-frame.jpg",
      "prompt": "镜头缓慢推进，人物转身看向远方",
      "model_name": "MiniMax-H3",
      "duration": "5",
      "resolution": "768P"
    }
  }'
```

#### `params` 参数

| 参数名 | 类型 | 必传 | 说明 |
| --- | --- | --- | --- |
| `image` | string（图片 URL） | 是 | 首帧图；大小不超过 `30MB`，宽、高各 `256`～`5760px` |
| `image_tail` | string（图片 URL） | 否 | 尾帧图；大小不超过 `30MB`，宽、高各 `256`～`5760px` |
| `prompt` | string | 是 | 结合图片描述生成内容，可 @ 引用素材，最大 `7000` 字符 |
| `model_name` | string | 是 | 固定值 `MiniMax-H3`，不可修改 |
| `duration` | string | 是 | 可选 `4`、`5`、`6`、`7`、`8`、`9`、`10`、`11`、`12`、`13`、`14`、`15`，单位秒 |
| `resolution` | string | 是 | 可选 `768P`、`2K` |

H3 图片要求：

| 限制项 | 要求 |
| --- | --- |
| URL | 必须可从公网访问 |
| 单图大小 | 不超过 `30MB` |
| 格式 | `jpg`、`jpeg`、`png`、`webp`、`heic`、`heif` |
| 宽、高 | 各 `256`～`5760px` |

首帧和尾帧均应满足上述图片要求。

### 3.2 Hailuo-2.3-Fast / Hailuo-2.3 / Hailuo-02

#### 请求示例

根据目标模型替换 `apiId` 和 `model`。以下示例使用支持首尾帧控制的 Hailuo-02：

```bash
curl -X POST "https://model.jdcloud.com/joycreator/openApi/submitTask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${your_app_key}" \
  -H "x-jdcloud-request-id: ${unique_request_id}" \
  -d '{
    "apiId": "457",
    "params": {
      "first_frame_image": "https://example.com/first-frame.jpg",
      "last_frame_image": "https://example.com/last-frame.jpg",
      "prompt": "镜头缓慢推进，人物转身看向远方",
      "model": "MiniMax-Hailuo-02",
      "duration": 6,
      "resolution": "1080P"
    }
  }'
```

使用 Hailuo-2.3 或 Hailuo-2.3-Fast 时，不要传 `last_frame_image`。

#### `params` 参数

| 参数名 | 类型 | 必传 | 说明 |
| --- | --- | --- | --- |
| `first_frame_image` | string | 是 | 视频首帧图片的公网可访问 URL |
| `last_frame_image` | string | 否 | 视频尾帧图片的公网可访问 URL，仅 Hailuo-02 支持 |
| `prompt` | string | 是 | 描述视频运动、风格或内容的提示词 |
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
  "requestId": "79d34c4160d44da780807344def70f20",
  "error": null,
  "result": {
    "result": {
      "appId": "${your_app_id}",
      "genTaskId": "任务ID:用于查询任务状态",
      "error": null,
      "exactError": null,
      "errorParamName": null,
      "success": true,
      "requestId": "79d34c4160d44da780807344def70f20"
    }
  }
}
```

最新 H3 文档中，业务数据位于 `result.result`。提交成功后请保存其中的 `genTaskId`。

### 4.2 Hailuo-02 / Hailuo-2.3 系列响应结构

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

- `apiId`、模型字段名、模型值及图片字段必须使用同一行映射，不能交叉组合。
- Hailuo-02 / 2.3 系列使用 `model` 和 `first_frame_image`；H3 使用 `model_name` 和 `image`。
- Hailuo-02 的尾帧字段为 `last_frame_image`；H3 的尾帧字段为 `image_tail`。
- Hailuo-2.3 和 Hailuo-2.3-Fast 不支持尾帧控制。
- 首帧必传，尾帧可选；不能只传尾帧。
- 各模型的 `duration` 和 `resolution` 必须使用对应章节中的枚举值。
- H3 的 `apiId` 固定为 `468`，`model_name` 固定为 `MiniMax-H3`，不可修改。
- H3 首帧和尾帧图片均不得超过 `30MB`，宽、高各为 `256`～`5760px`。
- 所有图片 URL 必须可从公网访问。
- `x-jdcloud-request-id` 每次请求不要重复。
- 保存提交响应中的 `genTaskId`，供任务查询使用。
