# Retrieval And Citations

检索流程：

1. 对 query 生成 embedding。
2. 使用 `knowledge_base_id` payload filter 查询 Qdrant。
3. 返回 topK chunks。
4. 如果系统设置启用 Rerank 且配置完整，则对这 topK chunks 做重排。
5. 返回最终 topK chunks。
6. 每个 chunk 包含 source metadata。

## 引用格式

`vue-ai-chat` 展示引用时使用统一 source card：

- 文档名。
- PDF 页码，或网页 URL。
- 命中片段摘要。
- 最终 score。未启用 Rerank 时为向量分数；启用 Rerank 时为重排分数，并保留 `vector_score` 供调试。

没有真实 URL 时不伪造链接，只展示文档名和页码。

## 注入模型上下文

`vue-ai-chat` 将检索结果作为 system message 的“企业知识库资料”注入。模型需要基于资料回答，并在回答无法由资料支持时说明不足。
