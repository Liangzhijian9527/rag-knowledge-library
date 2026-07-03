<template>
  <main class="login-page">
    <el-card class="login-card">
      <h1>RAG Knowledge</h1>
      <el-form @submit.prevent="submit">
        <el-form-item>
          <el-input v-model="username" placeholder="管理员账号" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="password" placeholder="密码" type="password" show-password />
        </el-form-item>
        <el-alert v-if="error" :title="error" type="error" show-icon />
        <el-button type="primary" native-type="submit" :loading="loading">登录</el-button>
      </el-form>
    </el-card>
  </main>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const username = ref('admin')
const password = ref('ChangeMe123!')
const loading = ref(false)
const error = ref('')

async function submit() {
  loading.value = true
  error.value = ''
  try {
    await auth.login(username.value, password.value)
    await router.push('/')
  } catch (err) {
    error.value = err instanceof Error ? err.message : '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
}

.login-card {
  width: 360px;
}

.login-card h1 {
  margin: 0 0 20px;
}
</style>

