# Vue AI Chat Integration

`vue-ai-chat` 作为 RAG 消费端，只暴露管理员连接配置。

## 管理员配置

配置项：

- `rag_enabled`
- `rag_service_url`
- `rag_api_key`
- `rag_knowledge_base_id`
- `rag_knowledge_base_name`
- `rag_top_k`

管理员可测试连接、拉取知识库列表、选择默认知识库。

## 普通用户行为

- 不显示知识库设置。
- 不显示知识库开关。
- 不显示知识库选择器。
- 如果管理员启用知识库，聊天自动使用已配置知识库。

## 聊天接入

1. 后端收到用户消息。
2. 如果 RAG 已启用，调用 RAG `/api/search`。
3. 把检索结果注入 system message。
4. 模型回答完成后，assistant message 保存 sources。
5. 前端在回答底部展示引用来源。

