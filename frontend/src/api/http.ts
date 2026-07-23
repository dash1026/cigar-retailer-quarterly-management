import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

export const http = axios.create({ baseURL: '/api/v1', withCredentials: true, timeout: 10 * 60 * 1000 })
let csrfToken = ''

export function setCsrfToken(token: string) {
  csrfToken = token
}

export async function refreshCsrfToken() {
  const data: any = await http.get('/auth/csrf')
  setCsrfToken(data.csrfToken)
  return csrfToken
}

http.interceptors.request.use(config => {
  const method = (config.method || 'get').toUpperCase()
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrfToken) {
    config.headers = config.headers || {}
    config.headers['X-CSRF-Token'] = csrfToken
  }
  return config
})

http.interceptors.response.use(
  r => {
    if (r.config.responseType === 'blob') return r.data
    if (r.data?.code && r.data.code !== 0) throw new Error(r.data.message || '请求失败')
    return r.data.data
  },
  err => {
    const code = err.response?.data?.code
    const message = err.response?.data?.message || err.message || '请求失败'
    if (code === 40101 || code === 40102) router.push('/login')
    ElMessage.error(message)
    return Promise.reject(err)
  }
)
