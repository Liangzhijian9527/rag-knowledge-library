# Chunking And Embedding

## 默认切块

- `chunk_size=1000`
- `chunk_overlap=150`
- 优先按空行和段落切分。
- 单段过长时按字符长度继续切分。

## Embedding

Embedding 使用 OpenAI-compatible `/embeddings` 接口：

- `base_url`
- `api_key`
- `model`

请求批量发送，返回向量后写入 Qdrant。Qdrant payload 保存知识库、文档、来源、页码、标题和 chunk 文本。

## Qdrant

集合名默认 `rag_chunks`。所有知识库共用集合，通过 payload 的 `knowledge_base_id` 过滤。

