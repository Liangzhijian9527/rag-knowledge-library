# API Reference

所有 `/api/search`、`/api/debug-search` 和管理型 API 都需要认证。管理后台使用登录态，`vue-ai-chat` 使用 `Authorization: Bearer <RAG_API_KEY>`。

## Auth

- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`

## Knowledge Bases

- `GET /api/knowledge-bases`
- `POST /api/knowledge-bases`
- `GET /api/knowledge-bases/{id}`
- `PUT /api/knowledge-bases/{id}`
- `DELETE /api/knowledge-bases/{id}`

知识库字段：`id`、`name`、`description`、`created_at`、`updated_at`。

## Documents

- `POST /api/knowledge-bases/{id}/documents/upload`
- `POST /api/knowledge-bases/{id}/documents/web`
- `GET /api/knowledge-bases/{id}/documents`
- `GET /api/documents/{id}`
- `GET /api/documents/{id}/content`
- `DELETE /api/documents/{id}`

文档状态：`queued`、`processing`、`completed`、`failed`。

`GET /api/documents/{id}/content` 返回文档原始可读内容和已入库片段：

```json
{
  "document": {
    "id": "doc_xxx",
    "knowledge_base_id": "kb_xxx",
    "title": "文档标题",
    "source_type": "web",
    "source_url": "https://example.com",
    "status": "completed",
    "error_message": "",
    "created_at": "2026-07-02T00:00:00Z",
    "updated_at": "2026-07-02T00:00:00Z"
  },
  "source_available": true,
  "source_message": "",
  "source_content": "清洗后的原始正文",
  "chunks": [
    {
      "id": "chunk_xxx",
      "chunk_index": 0,
      "heading": "标题",
      "page": null,
      "content": "实际入库片段"
    }
  ]
}
```

## Tasks

- `GET /api/tasks/{id}`
- `POST /api/tasks/{id}/retry`

任务状态：`queued`、`processing`、`completed`、`failed`。

## Search

`POST /api/search`

```json
{
  "query": "用户问题",
  "knowledge_base_id": "kb_xxx",
  "top_k": 5
}
```

返回：

```json
{
  "query": "用户问题",
  "knowledge_base_id": "kb_xxx",
  "results": [
    {
      "chunk_id": "chunk_xxx",
      "document_id": "doc_xxx",
      "document_title": "文档标题",
      "source_type": "pdf",
      "source_url": null,
      "page": 3,
      "score": 0.82,
      "vector_score": 0.76,
      "rerank_score": 0.82,
      "content": "命中的文本片段"
    }
  ]
}
```

`POST /api/debug-search` 使用相同入参，额外返回 embedding 模型、向量集合名和原始 payload 摘要，用于管理后台调试。Embedding 或 Qdrant 调用失败时返回可读错误，例如 `Embedding failed: model endpoint returned 404` 或 `Qdrant search failed: ...`，管理后台会映射为中文提示。

`score` 为当前最终排序分数：未启用 Rerank 时等于 `vector_score`，启用 Rerank 时等于 `rerank_score`。Rerank 按请求 `top_k` 的数量执行，不额外增加召回倍数。

## Settings

- `GET /api/settings`
- `PUT /api/settings`
- `POST /api/settings/test-embedding`
- `POST /api/settings/test-rerank`

设置包含 Embedding Base URL、模型名、切块大小、切块 overlap、Rerank 开关/Base URL/模型和 API Key 状态。API Key 更新时只写入新值，不返回明文。

`POST /api/settings/test-embedding` 使用当前已保存设置发送一条短文本 embedding 测试请求，返回 Base URL、模型、配置维度、实际返回维度和错误原因：

```json
{
  "ok": true,
  "base_url": "https://api.openai.com/v1",
  "model": "text-embedding-3-small",
  "configured_dimensions": 1536,
  "actual_dimensions": 1536,
  "error_message": ""
}
```

`POST /api/settings/test-rerank` 使用当前已保存 Rerank 设置发送一条测试请求，返回 Base URL、模型、返回结果数和错误原因：

```json
{
  "ok": true,
  "base_url": "https://rerank.example.com/v1",
  "model": "rerank-model",
  "returned_results": 2,
  "error_message": ""
}
```
