# RAG Knowledge Library

RAG Knowledge Library 是独立部署的企业知识库服务，负责文档导入、切块、Embedding 入库、向量检索、引用来源返回和检索调试。`vue-ai-chat` 只作为消费端，通过管理员配置连接本服务。

## 模块

- `backend`：FastAPI API 服务，提供管理后台 API 和对外检索 API。
- `worker`：Celery Worker，执行解析、切块、Embedding、Qdrant 入库任务。
- `frontend`：Vue 3 + Element Plus 管理后台。
- `postgres`：保存知识库、文档、任务和系统设置等元数据。
- `redis`：Celery broker 和 result backend。
- `qdrant`：保存向量和 chunk payload。
- `storage`：保存上传的 PDF / Markdown 原文件。

## 默认端口

- RAG API：`http://127.0.0.1:8091`
- RAG Admin UI：`http://127.0.0.1:5174`
- Postgres：`127.0.0.1:5433`
- Redis：`127.0.0.1:6379`
- Qdrant：`127.0.0.1:6333`

## 基本流程

1. 管理员登录 RAG Admin UI。
2. 创建知识库。
3. 上传 PDF / Markdown，或导入网页 URL。
4. Worker 异步解析、切块、Embedding、入库。
5. 在检索调试页验证命中片段。
6. 在 `vue-ai-chat` 管理员设置中配置 RAG URL、API Key 和知识库。
7. 普通用户聊天时自动使用管理员配置好的知识库。

