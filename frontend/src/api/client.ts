export const API_BASE = '/api'

export interface KnowledgeBase {
  id: string
  name: string
  description: string
  created_at: string
  updated_at: string
}

export interface DocumentItem {
  id: string
  knowledge_base_id: string
  title: string
  source_type: 'pdf' | 'markdown' | 'web'
  source_url: string | null
  status: 'queued' | 'processing' | 'completed' | 'failed'
  error_message: string
  created_at: string
  updated_at: string
}

export interface DocumentChunkContent {
  id: string
  chunk_index: number
  heading: string | null
  page: number | null
  content: string
}

export interface DocumentContent {
  document: DocumentItem
  source_available: boolean
  source_message: string
  source_content: string
  chunks: DocumentChunkContent[]
}

export interface SearchResult {
  chunk_id: string
  document_id: string
  document_title: string
  source_type: string
  source_url: string | null
  page: number | null
  score: number
  vector_score: number
  rerank_score: number | null
  content: string
}

export interface Settings {
  embedding_base_url: string
  embedding_model: string
  embedding_dimensions: number
  chunk_size: number
  chunk_overlap: number
  has_embedding_api_key: boolean
  has_rag_api_key: boolean
  rerank_enabled: boolean
  rerank_base_url: string
  rerank_model: string
  has_rerank_api_key: boolean
}

export interface EmbeddingTestResponse {
  ok: boolean
  base_url: string
  model: string
  configured_dimensions: number
  actual_dimensions: number | null
  error_message: string
}

export interface RerankTestResponse {
  ok: boolean
  base_url: string
  model: string
  returned_results: number
  error_message: string
}

export function displayError(error: unknown): string {
  const message = error instanceof Error ? error.message : String(error || '')
  if (message.includes('Rerank failed: model endpoint returned 404')) {
    return 'Rerank 调用失败：模型不存在或接口返回 404'
  }
  if (message.includes('Rerank failed: API key is invalid or unauthorized')) {
    return 'Rerank 调用失败：API Key 无效或未授权'
  }
  if (message.includes('Rerank failed: API key does not have permission')) {
    return 'Rerank 调用失败：API Key 没有权限'
  }
  if (message.includes('Rerank failed: request timed out')) {
    return 'Rerank 调用失败：请求超时'
  }
  if (message.startsWith('Rerank failed:')) {
    return `Rerank 失败：${message.replace('Rerank failed:', '').trim()}`
  }
  if (message.includes('Embedding failed: model endpoint returned 404')) {
    return 'Embedding 调用失败：模型不存在或接口返回 404'
  }
  if (message.includes('Embedding failed: API key is invalid or unauthorized')) {
    return 'Embedding 调用失败：API Key 无效或未授权'
  }
  if (message.includes('Embedding failed: API key does not have permission')) {
    return 'Embedding 调用失败：API Key 没有权限'
  }
  if (message.includes('Embedding failed: request timed out')) {
    return 'Embedding 调用失败：请求超时'
  }
  if (message.startsWith('Embedding failed:')) {
    return `Embedding 失败：${message.replace('Embedding failed:', '').trim()}`
  }
  if (message.includes('Qdrant search failed:')) {
    return '向量数据库检索失败，请检查 Qdrant 服务'
  }
  if (message.includes('Qdrant upsert failed:')) {
    return `向量库写入失败：${message.replace('Qdrant upsert failed:', '').trim()}`
  }
  if (message.includes('Web fetch failed: URL returned 404')) {
    return '网页抓取失败：目标页面返回 404'
  }
  if (message.includes('No text extracted')) {
    return '未解析到可入库文本'
  }
  return message ? `处理失败：${message}` : '处理失败：未知错误'
}

export function documentStatusLabel(status: DocumentItem['status']): string {
  return {
    queued: '排队中',
    processing: '处理中',
    completed: '已完成',
    failed: '失败'
  }[status]
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(init.headers || {}) },
    ...init
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }))
    throw new Error(error.detail || response.statusText)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export async function upload<T>(path: string, file: File): Promise<T> {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    credentials: 'include',
    body: form
  })
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: response.statusText }))
    throw new Error(error.detail || response.statusText)
  }
  return response.json() as Promise<T>
}
