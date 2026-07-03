# Data Model

## KnowledgeBase

- `id`：字符串主键，例如 `kb_<uuid>`。
- `name`：知识库名称。
- `description`：说明。
- `created_at` / `updated_at`：时间戳。

## Document

- `id`：字符串主键，例如 `doc_<uuid>`。
- `knowledge_base_id`：所属知识库。
- `title`：文档标题。
- `source_type`：`pdf`、`markdown`、`web`。
- `source_url`：网页 URL，可为空。
- `file_path`：本地文件路径，可为空。
- `status`：`queued`、`processing`、`completed`、`failed`。
- `error_message`：失败原因。

## DocumentChunk

- `id`：字符串主键，例如 `chunk_<uuid>`。
- `document_id`：所属文档。
- `knowledge_base_id`：所属知识库。
- `content`：切块文本。
- `chunk_index`：文档内序号。
- `page`：PDF 页码，可为空。
- `heading`：Markdown 或网页标题路径，可为空。
- `qdrant_point_id`：Qdrant point id。

## IngestionTask

- `id`：字符串主键，例如 `task_<uuid>`。
- `document_id`：关联文档。
- `status`：`queued`、`processing`、`completed`、`failed`。
- `progress`：0-100。
- `error_message`：失败原因。

## Settings

系统设置保存单行配置，包括 Embedding 接口、模型名、切块参数和服务 API Key hash。

