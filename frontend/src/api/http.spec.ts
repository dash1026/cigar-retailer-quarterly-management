import type { AxiosAdapter, InternalAxiosRequestConfig } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('element-plus', () => ({ ElMessage: { error: vi.fn() } }))
vi.mock('../router', () => ({ default: { push: vi.fn() } }))

import { http, setCsrfToken } from './http'

describe('http client', () => {
  const originalAdapter = http.defaults.adapter

  afterEach(() => {
    http.defaults.adapter = originalAdapter
    setCsrfToken('')
  })

  it('adds CSRF header to mutating requests', async () => {
    let captured: InternalAxiosRequestConfig | undefined
    const adapter: AxiosAdapter = async config => {
      captured = config
      return {
        data: { code: 0, message: 'success', data: { ok: true } },
        status: 200,
        statusText: 'OK',
        headers: {},
        config,
        request: {}
      }
    }
    http.defaults.adapter = adapter
    setCsrfToken('csrf-test-token')

    const result = await http.post('/periods', { year: 2026, quarter: 2 })

    expect(result).toEqual({ ok: true })
    expect(captured?.headers?.get?.('X-CSRF-Token')).toBe('csrf-test-token')
  })

  it('does not add CSRF header to safe GET requests', async () => {
    let captured: InternalAxiosRequestConfig | undefined
    http.defaults.adapter = async config => {
      captured = config
      return {
        data: { code: 0, message: 'success', data: [] },
        status: 200,
        statusText: 'OK',
        headers: {},
        config,
        request: {}
      }
    }
    setCsrfToken('csrf-test-token')

    await http.get('/periods')

    expect(captured?.headers?.get?.('X-CSRF-Token')).toBeUndefined()
  })

  it('returns blob responses without API envelope unwrapping', async () => {
    const blob = new Blob(['xlsx-data'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    http.defaults.adapter = async config => ({
      data: blob,
      status: 200,
      statusText: 'OK',
      headers: {},
      config,
      request: {}
    })

    const result = await http.get('/cigar-records/export', { responseType: 'blob' })

    expect(result).toBe(blob)
  })
})
