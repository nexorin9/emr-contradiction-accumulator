# EMR Contradiction Accumulator API Documentation

病历矛盾累积器 API 文档

---

## 目录

- [API 端点概览](#api-端点概览)
- [身份认证](#身份认证)
- [数据模型](#数据模型)
- [端点详细说明](#端点详细说明)
- [错误码](#错误码)
- [示例](#示例)

---

## API 端点概览

| 方法 | 端点 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查 |
| `POST` | `/analyze` | 单患者分析 |
| `POST` | `/analyze-batch` | 批量分析 |
| `GET` | `/report/{report_id}` | 获取报告 |
| `GET` | `/reports` | 列出所有报告 |
| `GET` | `/` | Web 界面首页 |
| `GET` | `/detail/{report_id}` | 患者详情页 |

---

## 身份认证

当前版本暂无身份认证要求。所有 API 均可匿名访问。

---

## 数据模型

### AnalyzeRequest

分析请求模型。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `patient_id` | string | 是 | 患者ID |
| `documents` | array | 是 | 病历文档数组 |
| `options` | object | 否 | 可选配置 |

### Document

病历文档模型。

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 文档ID |
| `type` | string | 文档类型（如：门诊记录、住院记录、医嘱单） |
| `timestamp` | string | 时间戳（ISO 8601） |
| `content` | string | 文档内容（文本） |
| `metadata` | object | 元数据 |

### Contradiction

矛盾模型。

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 矛盾ID |
| `type` | string | 矛盾类型（TEMPORAL/NUMERICAL/LOGICAL/SEMANITIC） |
| `severity` | integer | 严重程度（1-5） |
| `path` | array | 传播路径（事件ID列表） |
| `impact_score` | float | 影响分数 |
| `explanation` | string | 矛盾说明 |

### Report

报告模型。

| 字段 | 类型 | 说明 |
|------|------|------|
| `report_id` | string | 报告ID |
| `patient_id` | string | 患者ID |
| `contradiction_count` | integer | 矛盾总数 |
| `risk_score` | float | 风险评分（0-10） |
| `contradictions` | array | 矛盾列表 |
| `path_graph` | object | 传播路径图 |
| `timestamp` | string | 分析时间 |

---

## 端点详细说明

### GET /health

健康检查端点。

**响应示例：**
```json
{
  "status": "ok",
  "service": "emr-contradiction-accumulator"
}
```

**状态码：**
- `200 OK` - 服务正常

---

### POST /analyze

单患者分析端点。

**请求示例：**
```json
{
  "patient_id": "PAT001",
  "documents": [
    {
      "id": "DOC001",
      "type": "门诊记录",
      "timestamp": "2024-01-15T10:00:00Z",
      "content": "患者主诉：发热3天，体温最高达39.5℃。既往史：高血压病史5年。",
      "metadata": {}
    },
    {
      "id": "DOC002",
      "type": "医嘱单",
      "timestamp": "2024-01-15T10:30:00Z",
      "content": "体温第1天记录为36.5℃。降压药未加量。",
      "metadata": {}
    }
  ],
  "options": {
    "verbose": false
  }
}
```

**响应示例：**
```json
{
  "success": true,
  "patient_id": "PAT001",
  "report_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "contradiction_count": 2,
  "risk_score": 6.5,
  "message": null
}
```

**状态码：**
- `200 OK` - 分析成功
- `400 Bad Request` - 请求格式错误
- `500 Internal Server Error` - 服务器错误

---

### POST /analyze-batch

批量分析端点。

**请求示例：**
```json
{
  "patients": [
    {
      "patient_id": "PAT001",
      "documents": [...]
    },
    {
      "patient_id": "PAT002",
      "documents": [...]
    }
  ]
}
```

**响应示例：**
```json
{
  "success": true,
  "patient_count": 2,
  "total_contradictions": 5,
  "risk_score": 7.2,
  "report": {
    "contradiction_count": 5,
    "risk_score": 7.2,
    "contradictions": [...]
  }
}
```

**状态码：**
- `200 OK` - 批量分析成功
- `400 Bad Request` - 请求格式错误
- `500 Internal Server Error` - 服务器错误

---

### GET /report/{report_id}

获取单个报告。

**路径参数：**

| 参数 | 类型 | 说明 |
|------|------|------|
| `report_id` | string | 报告ID（UUID格式） |

**响应示例：**
```json
{
  "success": true,
  "report": {
    "report_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "patient_id": "PAT001",
    "contradiction_count": 2,
    "risk_score": 6.5,
    "contradictions": [...],
    "path_graph": {...},
    "timestamp": "2024-01-15T10:30:00Z"
  }
}
```

**状态码：**
- `200 OK` - 报告存在
- `404 Not Found` - 报告不存在

---

### GET /reports

列出所有报告。

**查询参数：**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `limit` | integer | 10 | 返回数量限制 |
| `offset` | integer | 0 | 分页偏移 |

**响应示例：**
```json
{
  "success": true,
  "total": 15,
  "limit": 10,
  "offset": 0,
  "reports": [...]
}
```

**状态码：**
- `200 OK` - 查询成功

---

## 错误码

| 状态码 | 说明 |
|--------|------|
| `400 Bad Request` | 请求格式错误或参数缺失 |
| `404 Not Found` | 资源不存在 |
| `500 Internal Server Error` | 服务器内部错误 |

**错误响应示例：**
```json
{
  "detail": "Error message description"
}
```

---

## 示例

### Python 示例

```python
import requests
import json

# 配置
BASE_URL = "http://localhost:8000"

# 1. 健康检查
response = requests.get(f"{BASE_URL}/health")
print(response.json())

# 2. 单患者分析
patient_data = {
    "patient_id": "PAT001",
    "documents": [
        {
            "id": "DOC001",
            "type": "门诊记录",
            "timestamp": "2024-01-15T10:00:00Z",
            "content": "患者主诉：发热3天，体温最高达39.5℃。",
            "metadata": {}
        }
    ]
}

response = requests.post(
    f"{BASE_URL}/analyze",
    json=patient_data
)
result = response.json()
print(f"Report ID: {result['report_id']}")

# 3. 获取报告
report_id = result['report_id']
response = requests.get(f"{BASE_URL}/report/{report_id}")
report = response.json()
print(json.dumps(report, indent=2, ensure_ascii=False))
```

### cURL 示例

```bash
# 健康检查
curl http://localhost:8000/health

# 单患者分析
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "PAT001",
    "documents": [
      {
        "id": "DOC001",
        "type": "门诊记录",
        "timestamp": "2024-01-15T10:00:00Z",
        "content": "发热3天",
        "metadata": {}
      }
    ]
  }'

# 获取报告
curl http://localhost:8000/report/a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

### JavaScript 示例

```javascript
const axios = require('axios');

const BASE_URL = 'http://localhost:8000';

// 单患者分析
async function analyzePatient() {
  const response = await axios.post(`${BASE_URL}/analyze`, {
    patient_id: 'PAT001',
    documents: [
      {
        id: 'DOC001',
        type: '门诊记录',
        timestamp: '2024-01-15T10:00:00Z',
        content: '发热3天',
        metadata: {}
      }
    ]
  });

  console.log('Report ID:', response.data.report_id);
  return response.data.report_id;
}

// 获取报告
async function getReport(reportId) {
  const response = await axios.get(`${BASE_URL}/report/${reportId}`);
  console.log(response.data);
}

analyzePatient().then(reportId => getReport(reportId));
```

---

## OpenAPI 规范

API 遵循 OpenAPI 3.0 规范，可通过以下方式访问：

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

启动服务后，直接在浏览器中访问上述地址即可查看交互式 API 文档。

---

## 更新日志

### v0.1.0 (当前版本)

- 初始版本
- 支持单患者和批量分析
- 支持报告查询和列表
- 支持 Web 界面访问

---

## 技术支持

如有问题，请查阅项目 README 或联系开发团队。
