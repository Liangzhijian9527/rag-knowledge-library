<template>
  <section>
    <div class="page-header">
      <h2>检索调试</h2>
    </div>
    <div class="panel">
      <el-form label-width="90px">
        <el-form-item label="知识库">
          <el-select v-model="knowledgeBaseId" placeholder="选择知识库">
            <el-option v-for="kb in knowledgeBases" :key="kb.id" :label="kb.name" :value="kb.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="Query">
          <el-input v-model="query" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="Top K">
          <el-input-number v-model="topK" :min="1" :max="20" />
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="search">检索</el-button>
      </el-form>
    </div>
    <el-alert
      v-if="errorMessage"
      class="debug-alert"
      title="检索失败"
      :description="errorMessage"
      type="error"
      show-icon
      :closable="false"
    />
    <el-empty
      v-else-if="hasSearched && !loading && results.length === 0"
      description="知识库暂无可检索内容，请先完成文档入库"
    />
    <div v-for="result in results" :key="result.chunk_id" class="panel">
      <h3>
        {{ result.document_title }}
        <small class="muted">
          <template v-if="result.rerank_score !== null && result.rerank_score !== undefined">
            重排分数 {{ result.rerank_score.toFixed(4) }} / 向量分数 {{ result.vector_score.toFixed(4) }}
          </template>
          <template v-else>向量分数 {{ result.vector_score.toFixed(4) }}</template>
        </small>
      </h3>
      <p class="muted">{{ result.source_type }} {{ result.page ? `第 ${result.page} 页` : '' }} {{ result.source_url || '' }}</p>
      <p class="source-content">{{ result.content }}</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'

import { api, displayError, type KnowledgeBase, type SearchResult } from '../api/client'

const knowledgeBases = ref<KnowledgeBase[]>([])
const knowledgeBaseId = ref('')
const query = ref('')
const topK = ref(5)
const loading = ref(false)
const results = ref<SearchResult[]>([])
const errorMessage = ref('')
const hasSearched = ref(false)

async function load() {
  knowledgeBases.value = await api('/knowledge-bases')
  knowledgeBaseId.value = knowledgeBases.value[0]?.id || ''
}

async function search() {
  if (!knowledgeBaseId.value || !query.value.trim()) return
  loading.value = true
  errorMessage.value = ''
  hasSearched.value = true
  try {
    const response = await api<{ results: SearchResult[] }>('/debug-search', {
      method: 'POST',
      body: JSON.stringify({ knowledge_base_id: knowledgeBaseId.value, query: query.value, top_k: topK.value })
    })
    results.value = response.results
  } catch (error) {
    results.value = []
    errorMessage.value = displayError(error)
    ElMessage.error(errorMessage.value)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
