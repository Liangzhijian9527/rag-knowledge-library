<template>
  <section>
    <div class="page-header">
      <h2>系统设置</h2>
      <el-button type="primary" @click="save">保存设置</el-button>
    </div>
    <div class="panel">
      <div class="settings-summary-header">
        <h3>当前 Embedding 配置</h3>
        <el-button :loading="testingEmbedding" @click="testEmbedding">测试连接</el-button>
      </div>
      <div class="settings-grid">
        <div>
          <span class="muted">Base URL</span>
          <strong>{{ settings?.embedding_base_url || '未设置' }}</strong>
        </div>
        <div>
          <span class="muted">模型</span>
          <strong>{{ settings?.embedding_model || '未设置' }}</strong>
        </div>
        <div>
          <span class="muted">向量维度</span>
          <strong>{{ settings?.embedding_dimensions || '-' }}</strong>
        </div>
        <div>
          <span class="muted">切块参数</span>
          <strong>大小 {{ settings?.chunk_size || '-' }} / 重叠 {{ settings?.chunk_overlap || '-' }}</strong>
        </div>
        <div>
          <span class="muted">API Key</span>
          <strong>{{ settings?.has_embedding_api_key ? '已配置' : '未配置' }}</strong>
        </div>
        <div>
          <span class="muted">连接状态</span>
          <strong :class="embeddingStatusClass">{{ embeddingStatusText }}</strong>
        </div>
      </div>
      <p v-if="embeddingTestMessage" class="muted">{{ embeddingTestMessage }}</p>
    </div>
    <div class="panel">
      <div class="settings-summary-header">
        <h3>当前 Rerank 配置</h3>
        <el-button :loading="testingRerank" @click="testRerank">测试连接</el-button>
      </div>
      <div class="settings-grid">
        <div>
          <span class="muted">启用状态</span>
          <strong>{{ settings?.rerank_enabled ? '已启用' : '未启用' }}</strong>
        </div>
        <div>
          <span class="muted">Base URL</span>
          <strong>{{ settings?.rerank_base_url || '未设置' }}</strong>
        </div>
        <div>
          <span class="muted">模型</span>
          <strong>{{ settings?.rerank_model || '未设置' }}</strong>
        </div>
        <div>
          <span class="muted">API Key</span>
          <strong>{{ settings?.has_rerank_api_key ? '已配置' : '未配置' }}</strong>
        </div>
        <div>
          <span class="muted">连接状态</span>
          <strong :class="rerankStatusClass">{{ rerankStatusText }}</strong>
        </div>
      </div>
      <p v-if="rerankTestMessage" class="muted">{{ rerankTestMessage }}</p>
    </div>
    <div class="panel">
      <el-form label-width="150px">
        <el-form-item label="Embedding Base URL">
          <el-input v-model="form.embedding_base_url" />
        </el-form-item>
        <el-form-item label="Embedding API Key">
          <el-input v-model="form.embedding_api_key" type="password" placeholder="留空表示不修改" />
          <span class="muted">当前：{{ settings?.has_embedding_api_key ? '已配置' : '未配置' }}</span>
        </el-form-item>
        <el-form-item label="Embedding 模型">
          <el-input v-model="form.embedding_model" />
        </el-form-item>
        <el-form-item label="向量维度">
          <el-input-number v-model="form.embedding_dimensions" :min="1" />
        </el-form-item>
        <el-form-item label="切块大小">
          <el-input-number v-model="form.chunk_size" :min="100" />
        </el-form-item>
        <el-form-item label="切块重叠">
          <el-input-number v-model="form.chunk_overlap" :min="0" />
        </el-form-item>
        <el-form-item label="启用 Rerank">
          <el-switch v-model="form.rerank_enabled" />
        </el-form-item>
        <el-form-item label="Rerank Base URL">
          <el-input v-model="form.rerank_base_url" placeholder="https://example.com/v1" />
        </el-form-item>
        <el-form-item label="Rerank API Key">
          <el-input v-model="form.rerank_api_key" type="password" placeholder="留空表示不修改" />
          <span class="muted">当前：{{ settings?.has_rerank_api_key ? '已配置' : '未配置' }}</span>
        </el-form-item>
        <el-form-item label="Rerank 模型">
          <el-input v-model="form.rerank_model" />
        </el-form-item>
        <el-form-item label="RAG API Key">
          <el-input v-model="form.rag_api_key" type="password" placeholder="留空表示不修改" />
          <span class="muted">当前：{{ settings?.has_rag_api_key ? '已配置' : '未配置' }}</span>
        </el-form-item>
      </el-form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'

import { api, displayError, type EmbeddingTestResponse, type RerankTestResponse, type Settings } from '../api/client'

const settings = ref<Settings | null>(null)
const testingEmbedding = ref(false)
const testingRerank = ref(false)
const embeddingTestState = ref<'untested' | 'success' | 'failed'>('untested')
const rerankTestState = ref<'untested' | 'success' | 'failed'>('untested')
const embeddingTestMessage = ref('')
const rerankTestMessage = ref('')
const form = reactive({
  embedding_base_url: '',
  embedding_api_key: '',
  embedding_model: '',
  embedding_dimensions: 1536,
  chunk_size: 1000,
  chunk_overlap: 150,
  rerank_enabled: false,
  rerank_base_url: '',
  rerank_api_key: '',
  rerank_model: '',
  rag_api_key: ''
})

async function load() {
  const next = await api<Settings>('/settings')
  settings.value = next
  form.embedding_base_url = next.embedding_base_url
  form.embedding_model = next.embedding_model
  form.embedding_dimensions = next.embedding_dimensions
  form.chunk_size = next.chunk_size
  form.chunk_overlap = next.chunk_overlap
  form.rerank_enabled = next.rerank_enabled
  form.rerank_base_url = next.rerank_base_url
  form.rerank_model = next.rerank_model
  embeddingTestState.value = 'untested'
  embeddingTestMessage.value = ''
  rerankTestState.value = 'untested'
  rerankTestMessage.value = ''
}

async function save() {
  const payload = { ...form }
  if (!payload.embedding_api_key) delete (payload as Partial<typeof payload>).embedding_api_key
  if (!payload.rerank_api_key) delete (payload as Partial<typeof payload>).rerank_api_key
  if (!payload.rag_api_key) delete (payload as Partial<typeof payload>).rag_api_key
  settings.value = await api('/settings', { method: 'PUT', body: JSON.stringify(payload) })
  form.embedding_api_key = ''
  form.rerank_api_key = ''
  form.rag_api_key = ''
  ElMessage.success('设置已保存')
}

async function testEmbedding() {
  testingEmbedding.value = true
  try {
    const response = await api<EmbeddingTestResponse>('/settings/test-embedding', { method: 'POST' })
    if (response.ok) {
      embeddingTestState.value = 'success'
      embeddingTestMessage.value = `Embedding 连接正常，返回向量维度：${response.actual_dimensions}`
      ElMessage.success(embeddingTestMessage.value)
    } else {
      embeddingTestState.value = 'failed'
      embeddingTestMessage.value = displayError(new Error(response.error_message))
      ElMessage.error(`Embedding 连接失败：${embeddingTestMessage.value.replace(/^Embedding (调用)?失败：/, '')}`)
    }
  } catch (error) {
    embeddingTestState.value = 'failed'
    embeddingTestMessage.value = displayError(error)
    ElMessage.error(`Embedding 连接失败：${embeddingTestMessage.value}`)
  } finally {
    testingEmbedding.value = false
  }
}

async function testRerank() {
  testingRerank.value = true
  try {
    const response = await api<RerankTestResponse>('/settings/test-rerank', { method: 'POST' })
    if (response.ok) {
      rerankTestState.value = 'success'
      rerankTestMessage.value = `Rerank 连接正常，返回结果数：${response.returned_results}`
      ElMessage.success(rerankTestMessage.value)
    } else {
      rerankTestState.value = 'failed'
      rerankTestMessage.value = displayError(new Error(response.error_message))
      ElMessage.error(`Rerank 连接失败：${rerankTestMessage.value}`)
    }
  } catch (error) {
    rerankTestState.value = 'failed'
    rerankTestMessage.value = displayError(error)
    ElMessage.error(`Rerank 连接失败：${rerankTestMessage.value}`)
  } finally {
    testingRerank.value = false
  }
}

const embeddingStatusText = computed(() => {
  if (embeddingTestState.value === 'success') return '连接正常'
  if (embeddingTestState.value === 'failed') return '连接失败'
  return '未测试'
})

const rerankStatusText = computed(() => {
  if (rerankTestState.value === 'success') return '连接正常'
  if (rerankTestState.value === 'failed') return '连接失败'
  return '未测试'
})

const embeddingStatusClass = computed(() => ({
  'status-ok': embeddingTestState.value === 'success',
  'status-error': embeddingTestState.value === 'failed'
}))

const rerankStatusClass = computed(() => ({
  'status-ok': rerankTestState.value === 'success',
  'status-error': rerankTestState.value === 'failed'
}))

onMounted(load)
</script>
