# RAG Knowledge Library

独立企业知识库服务，包含 FastAPI、Celery、Redis、Qdrant、Postgres 和 Vue 3 + Element Plus 管理后台。

## 启动

```bash
cp .env.example .env
docker compose up --build
```

默认地址：

- API: http://127.0.0.1:8091
- Admin UI: http://127.0.0.1:5174

默认管理员：

- username: `admin`
- password: `ChangeMe123!`

更多说明见 `docs/`。

