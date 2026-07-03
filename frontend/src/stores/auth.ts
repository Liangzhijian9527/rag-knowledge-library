import { defineStore } from 'pinia'

import { api } from '../api/client'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null as { username: string; role: string } | null,
    loaded: false
  }),
  actions: {
    async loadMe() {
      try {
        this.user = await api('/auth/me')
      } catch {
        this.user = null
      } finally {
        this.loaded = true
      }
    },
    async login(username: string, password: string) {
      this.user = await api('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password })
      })
      this.loaded = true
    },
    async logout() {
      await api('/auth/logout', { method: 'POST' })
      this.user = null
    }
  }
})

