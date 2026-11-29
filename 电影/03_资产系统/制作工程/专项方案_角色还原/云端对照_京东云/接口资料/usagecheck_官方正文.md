# 用量明细查询接口

## 基本信息

> **接口描述**：`根据任务ID查询单条用量明细`
>
> **请求方式**：`GET`
>
> **请求地址**：`https://model.jdcloud.com/joycreator/openApi/usageDetail/{taskId}`
> **Content-Type**：`application/json`

---

## 请求头

| 参数                 | 必填 | 说明                 |
| :------------------- | :--- | :------------------- |
| Authorization        | 是   | 京东云账号AppKey     |

## 响应字段 result

| 字段            | 类型    | 说明         |
| :-------------- | :------ | :----------- |
| appId           | string  | 应用ID       |
| appName         | string  | 应用名称     |
| resourceId      | string  | 资源ID       |
| modelName       | string  | 模型名称     |
| resultNum       | int     | 结果数       |
| finishTime      | string  | 完成时间     |
| genTaskId       | long    | 任务ID       |
| serviceCodeName | string  | 产品名称     |
| billItem        | string  | 计费项       |
| billItemName    | string  | 计费项信息   |
| billItemUnit    | string  | 计费项单位   |
| usageValue      | decimal | 计费项用量值 |
| billId          | string  | 账单编号     |
| deductValue     | decimal | 抵扣用量值   |
| unitPrice       | decimal | 单价         |
| billFee         | decimal | 原价         |
| actualFee       | decimal | 应付         |

## curl 请求示例

```bash
curl -X GET "https://model.jdcloud.com/joycreator/openApi/usageDetail/123456789" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${your_app_key}" \
  -H "x-jdcloud-request-id: ${request-id or trace-id}" 
```



## 成功返回 JSON 示例

```json
{
  "requestId": "s-05c27ffaf2974f5ebbabbc5751c32773",
  "error": null,
  "result": {
      "appId": "opqsmbvamapqrlaymd9c",
      "appName": "智能绘图应用",
      "resourceId": "aic-pj8ngmqcpf",
      "modelName": "海螺 image-01",
      "resultNum": 1,
      "finishTime": "2026-07-10 10:15:23",
      "genTaskId": 10012345,
      "serviceCodeName": "京东云灵境",
      "billItem": "minimax.image-generation.i01",
      "billItemName": "图片生成",
      "billItemUnit": "张",
      "usageValue": 1.0,
      "billId": "minimax.image-generation.i01",
      "deductValue": 0.0,
      "unitPrice": 0.45,
      "billFee": 0.45,
      "actualFee": 0.4
  }
}
```

## 无数据返回 JSON 示例

```json
{
  "requestId": "s-05c27ffaf2974f5ebbabbc5751c32773",
  "error": null,
  "result": {}
}
```



## 失败返回 JSON 示例

```json
{
  "requestId": "s-05c27ffaf2974f5ebbabbc5751c32773",
  "error": { "code": 19, "message": "invalid_api_key", "status": null },
  "result": {}
}
```



## 重要说明

- **数据延迟约1小时**，生成作品一个小时后再进行查询，非实时，请勿据此做实时对账。
  - **限流策略**：单账号 QPS ≤ 1，建议查询间隔 ≥ 5 秒；同一 genTaskId 结果稳定后无需重复查询，建议客户端缓存结果，避免频繁调用触发限流(HTTP 429)。