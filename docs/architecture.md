# Architecture

RAG Knowledge Library 是独立服务，不复用 `vue-ai-chat` 的用户系统和数据库。

## 组件关系

```mermaid
flowchart LR
  Admin["RAG Admin UI"] --> API["FastAPI API"]
  VueChat["vue-ai-chat"] --> API
  API --> Postgres["Postgres metadata"]
  API --> Redis["Redis broker/result"]
  API --> Qdrant["Qdrant vector store"]
  API --> Storage["Local storage"]
  Worker["Celery worker"] --> Redis
  Worker --> Postgres
  Worker --> Qdrant
  Worker --> Storage
  Worker --> Embedding["OpenAI-compatible embeddings"]
```

## 职责边界

- RAG 服务负责知识库管理、文档索引和检索。
- RAG 管理后台负责知识库运营，不暴露给普通聊天用户。
- `vue-ai-chat` 负责管理员连接配置、聊天上下文注入和引用展示。
- 普通用户没有知识库开关，也不能选择知识库。

## 数据流

- 导入：API 创建文档和任务记录，Celery 执行解析、切块、Embedding 和 Qdrant upsert。
- 检索：API 将 query embedding 后查询 Qdrant，返回 chunk 和 source metadata。
- 聊天：`vue-ai-chat` 后端调用 `/api/search`，把检索片段注入模型 system message，并保存 sources 给前端展示。

