<template>
  <section>
    <div class="page-header">
      <h2>知识库管理</h2>
      <el-button type="primary" @click="createKb">创建知识库</el-button>
    </div>

    <div class="panel">
      <el-form inline>
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="企业制度库" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" placeholder="知识库说明" />
        </el-form-item>
      </el-form>
    </div>

    <el-row :gutter="16">
      <el-col :span="8">
        <div class="panel">
          <h3>知识库</h3>
          <el-table :data="knowledgeBases" highlight-current-row @current-change="selectKb">
            <el-table-column prop="name" label="名称" />
            <el-table-column width="90">
              <template #default="{ row }">
                <el-button link type="danger" @click.stop="deleteKb(row.id)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
      <el-col :span="16">
        <div class="panel">
          <h3>{{ activeKb?.name || '请选择知识库' }}</h3>
          <template v-if="activeKb">
            <el-tabs>
              <el-tab-pane label="上传文档">
                <el-upload :auto-upload="false" :on-change="onFileChange" :limit="1">
                  <el-button>选择 PDF / Markdown</el-button>
                </el-upload>
                <el-button type="primary" :disabled="!selectedFile" @click="uploadFile">上传并入库</el-button>
              </el-tab-pane>
              <el-tab-pane label="网页导入">
                <el-input v-model="webUrl" placeholder="https://example.com/page" />
                <el-button type="primary" @click="importWeb">导入网页</el-button>
              </el-tab-pane>
            </el-tabs>
            <el-table :data="documents" empty-text="暂无文档">
              <el-table-column prop="title" label="标题" />
              <el-table-column prop="source_type" label="类型" width="110" />
              <el-table-column label="状态" width="120">
                <template #default="{ row }">
                  {{ documentStatusLabel(row.status) }}
                </template>
              </el-table-column>
              <el-table-column label="错误">
                <template #default="{ row }">
                  <span v-if="row.error_message">{{ documentErrorLabel(row.error_message) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="130">
                <template #default="{ row }">
                  <el-button link type="primary" @click="viewDocument(row.id)">查看</el-button>
                  <el-button link type="danger" @click="deleteDocument(row.id)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </template>
        </div>
      </el-col>
    </el-row>

    <el-drawer v-model="contentDrawerVisible" size="60%" :title="contentDrawerTitle">
      <template v-if="documentContent">
        <div class="content-meta">
          <span>类型：{{ documentContent.document.source_type }}</span>
          <span>状态：{{ documentStatusLabel(documentContent.document.status) }}</span>
          <span v-if="documentContent.document.source_url">来源：{{ documentContent.document.source_url }}</span>
        </div>
        <el-tabs>
          <el-tab-pane label="原始内容">
            <pre v-if="documentContent.source_available" class="content-preview">{{ documentContent.source_content }}</pre>
            <el-empty v-else :description="documentContent.source_message || '暂无原始内容'" />
          </el-tab-pane>
          <el-tab-pane label="入库片段">
            <template v-if="documentContent.chunks.length">
              <div v-for="chunk in documentContent.chunks" :key="chunk.id" class="chunk-preview">
                <div class="chunk-meta">
                  <strong>#{{ chunk.chunk_index + 1 }}</strong>
                  <span v-if="chunk.page">第 {{ chunk.page }} 页</span>
                  <span v-if="chunk.heading">{{ chunk.heading }}</span>
                </div>
                <pre>{{ chunk.content }}</pre>
              </div>
            </template>
            <el-empty v-else description="暂无入库片段" />
          </el-tab-pane>
        </el-tabs>
      </template>
      <el-empty v-else description="请选择文档" />
    </el-drawer>
  </section>
</template>

<script setup lang="ts">
import type { UploadFile } from 'element-plus'
import { ElMessage, ElMessageBox } from 'element-plus'
import { onMounted, reactive, ref } from 'vue'

import {
  api,
  displayError,
  documentStatusLabel,
  upload,
  type DocumentContent,
  type DocumentItem,
  type KnowledgeBase
} from '../api/client'

const knowledgeBases = ref<KnowledgeBase[]>([])
const documents = ref<DocumentItem[]>([])
const activeKb = ref<KnowledgeBase | null>(null)
const selectedFile = ref<File | null>(null)
const webUrl = ref('')
const form = reactive({ name: '', description: '' })
const contentDrawerVisible = ref(false)
const documentContent = ref<DocumentContent | null>(null)
const contentDrawerTitle = ref('查看内容')

async function loadKnowledgeBases() {
  knowledgeBases.value = await api('/knowledge-bases')
  if (!activeKb.value && knowledgeBases.value[0]) selectKb(knowledgeBases.value[0])
}

async function selectKb(row: KnowledgeBase | null) {
  activeKb.value = row
  if (!row) return
  documents.value = await api(`/knowledge-bases/${row.id}/documents`)
}

async function createKb() {
  if (!form.name.trim()) return
  await api('/knowledge-bases', { method: 'POST', body: JSON.stringify(form) })
  form.name = ''
  form.description = ''
  await loadKnowledgeBases()
}

async function deleteKb(id: string) {
  await ElMessageBox.confirm('删除知识库会删除其中所有文档，确定继续？')
  await api(`/knowledge-bases/${id}`, { method: 'DELETE' })
  activeKb.value = null
  documents.value = []
  await loadKnowledgeBases()
}

function onFileChange(file: UploadFile) {
  selectedFile.value = file.raw || null
}

async function uploadFile() {
  if (!activeKb.value || !selectedFile.value) return
  try {
    await upload(`/knowledge-bases/${activeKb.value.id}/documents/upload`, selectedFile.value)
    ElMessage.success('已创建导入任务')
    selectedFile.value = null
    await selectKb(activeKb.value)
  } catch (error) {
    ElMessage.error(displayError(error))
  }
}

async function importWeb() {
  if (!activeKb.value || !webUrl.value.trim()) return
  try {
    await api(`/knowledge-bases/${activeKb.value.id}/documents/web`, {
      method: 'POST',
      body: JSON.stringify({ url: webUrl.value })
    })
    webUrl.value = ''
    ElMessage.success('已创建网页导入任务')
    await selectKb(activeKb.value)
  } catch (error) {
    ElMessage.error(displayError(error))
  }
}

function documentErrorLabel(message: string) {
  return displayError(new Error(message))
}

async function viewDocument(id: string) {
  contentDrawerVisible.value = true
  documentContent.value = null
  contentDrawerTitle.value = '查看内容'
  try {
    const content = await api<DocumentContent>(`/documents/${id}/content`)
    documentContent.value = content
    contentDrawerTitle.value = `查看内容：${content.document.title}`
  } catch (error) {
    ElMessage.error(displayError(error))
    contentDrawerVisible.value = false
  }
}

async function deleteDocument(id: string) {
  await api(`/documents/${id}`, { method: 'DELETE' })
  if (activeKb.value) await selectKb(activeKb.value)
}

onMounted(loadKnowledgeBases)
</script>
