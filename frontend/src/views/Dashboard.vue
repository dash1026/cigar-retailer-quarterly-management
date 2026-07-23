<template>
  <div class="page">
    <div class="toolbar">
      <el-input v-model="periodCode" placeholder="季度编码 2026-Q2" style="width: 180px" />
      <el-button @click="load">查询</el-button>
      <el-button @click="exportData">导出</el-button>
    </div>
    <div class="metric-grid">
      <div v-for="m in metrics" :key="m.label" class="metric">
        {{ m.label }}
        <strong>{{ m.value ?? '-' }}</strong>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { http } from '../api/http'
import { downloadXlsx } from '../api/download'

const periodCode = ref('')
const data = ref<any>({})
const metrics = computed(() => [
  { label: '当前数据', value: data.value.currentBatch },
  { label: '零售户总数', value: data.value.totalRetailers },
  { label: '普通终端', value: data.value.normalTerminalCount },
  { label: '规模终端', value: data.value.scaleTerminalCount },
  { label: '平均最终得分', value: data.value.averageFinalScore },
  { label: '警告行', value: data.value.warningRows },
  { label: '失败行', value: data.value.failedRows }
])

function params() {
  return { period_code: periodCode.value || undefined }
}

async function load() {
  data.value = await http.get('/dashboard/summary', { params: params() })
}

async function exportData() {
  await downloadXlsx('/dashboard/export', params(), '仪表盘汇总_导出.xlsx')
}

onMounted(load)
</script>
