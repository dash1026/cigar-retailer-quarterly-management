import { defineStore } from 'pinia'
import { http, refreshCsrfToken, setCsrfToken } from '../api/http'

export const useAuthStore = defineStore('auth', {
  state: () => ({ user: null as any }),
  getters: { permissions: s => new Set<string>(s.user?.permissions || []) },
  actions: {
    async load() { this.user = await http.get('/auth/me'); await refreshCsrfToken() },
    async login(username: string, password: string) {
      this.user = await http.post('/auth/login', { username, password })
      if (this.user?.csrfToken) setCsrfToken(this.user.csrfToken)
    },
    async logout() { await http.post('/auth/logout'); setCsrfToken(''); this.user = null }
  }
})
