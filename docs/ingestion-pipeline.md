# Ingestion Pipeline

导入由 FastAPI 接收请求，Celery Worker 异步执行。

## PDF

1. 上传 PDF 到 `storage/uploads`。
2. 创建 Document，状态为 `queued`。
3. 创建 IngestionTask。
4. Worker 使用 `pypdf` 按页提取文本。
5. 按默认切块策略切块，chunk metadata 保留页码。
6. 批量调用 Embedding。
7. 写入 Postgres chunks 和 Qdrant points。
8. 文档和任务状态改为 `completed`。

## Markdown

Markdown 文件保留标题层级作为 `heading` metadata。标题用于引用展示和调试检索，不改变正文内容。

## Web

网页导入通过 `httpx` 拉取 HTML，用 BeautifulSoup 提取标题和正文。source metadata 保留原 URL。新导入的网页会把清洗后的正文快照保存到 `storage/web/{knowledge_base_id}/{document_id}.txt`，用于管理后台查看原始网站内容；旧网页记录如果没有快照，则只展示已入库片段并提示无快照。

## 失败处理

- 任一步失败时，Document 和 IngestionTask 都标记为 `failed`。
- `error_message` 保存带阶段前缀的可读错误，例如 `Web fetch failed: URL returned 404`、`Embedding failed: model endpoint returned 404` 或 `Qdrant upsert failed: ...`。
- Markdown 和网页导入即使解析成功，也可能在 Embedding 阶段失败；管理后台会把这些阶段错误映射为中文提示。
- 管理后台可点击重试，重试会复用原文档并重新执行索引。
