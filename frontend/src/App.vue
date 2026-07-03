<template>
  <RouterView v-if="$route.path === '/login'" />
  <el-container v-else class="app-shell">
    <el-aside width="236px" class="sidebar">
      <h1>RAG Knowledge</h1>
      <el-menu router :default-active="$route.path">
        <el-menu-item index="/">仪表盘</el-menu-item>
        <el-menu-item index="/knowledge-bases">知识库</el-menu-item>
        <el-menu-item index="/debug-search">检索调试</el-menu-item>
        <el-menu-item index="/settings">系统设置</el-menu-item>
      </el-menu>
      <el-button text class="logout" @click="logout">退出登录</el-button>
    </el-aside>
    <el-main>
      <RouterView />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const router = useRouter()

async function logout() {
  await auth.logout()
  await router.push('/login')
}
</script>

