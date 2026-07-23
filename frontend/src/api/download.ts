import { http } from './http'

export async function downloadXlsx(url: string, params: Record<string, unknown>, filename: string) {
  const blob = await http.get(url, { params, responseType: 'blob' })
  const objectUrl = URL.createObjectURL(blob as unknown as Blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(objectUrl)
}
