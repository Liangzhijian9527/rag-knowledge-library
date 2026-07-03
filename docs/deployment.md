# Deployment

## Docker Compose

服务：

- `api`
- `worker`
- `frontend`
- `postgres`
- `redis`
- `qdrant`

## 环境变量

- `DATABASE_URL`
- `REDIS_URL`
- `QDRANT_URL`
- `JWT_SECRET`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `RAG_API_KEY`
- `EMBEDDING_BASE_URL`
- `EMBEDDING_API_KEY`
- `EMBEDDING_MODEL`

## 数据卷

- Postgres data
- Redis data
- Qdrant storage
- Uploaded files under `storage`

生产环境需要替换默认密码和 API Key。

