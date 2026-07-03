<template>
  <section>
    <div class="page-header">
      <h2>仪表盘</h2>
      <el-button type="primary" @click="$router.push('/knowledge-bases')">管理知识库</el-button>
    </div>
    <el-row :gutter="16">
      <el-col :span="8">
        <div class="panel">
          <p class="muted">知识库</p>
          <h3>{{ knowledgeBases.length }}</h3>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="panel">
          <p class="muted">文档</p>
          <h3>{{ documents.length }}</h3>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="panel">
          <p class="muted">失败文档</p>
          <h3>{{ failedDocuments.length }}</h3>
        </div>
      </el-col>
    </el-row>
    <div class="panel">
      <h3>最近文档</h3>
      <el-table :data="documents.slice(0, 8)" empty-text="暂无文档">
        <el-table-column prop="title" label="标题" />
        <el-table-column prop="source_type" label="类型" width="120" />
        <el-table-column prop="status" label="状态" width="120" />
      </el-table>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { api, type DocumentItem, type KnowledgeBase } from '../api/client'

const knowledgeBases = ref<KnowledgeBase[]>([])
const documents = ref<DocumentItem[]>([])
const failedDocuments = computed(() => documents.value.filter((item) => item.status === 'failed'))

async function load() {
  knowledgeBases.value = await api('/knowledge-bases')
  const all: DocumentItem[] = []
  for (const kb of knowledgeBases.value) {
    all.push(...(await api<DocumentItem[]>(`/knowledge-bases/${kb.id}/documents`)))
  }
  documents.value = all
}

onMounted(load)
</script>

