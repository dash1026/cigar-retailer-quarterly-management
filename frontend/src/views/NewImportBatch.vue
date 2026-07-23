<template>
  <div class="page">
    <el-form label-width="140px" class="import-form">
      <el-form-item label="年度">
        <el-input-number v-model="year" :disabled="loading" />
      </el-form-item>
      <el-form-item label="季度">
        <el-select v-model="quarter" :disabled="loading">
          <el-option v-for="q in [1, 2, 3, 4]" :key="q" :label="'第 ' + q + ' 季度'" :value="q" />
        </el-select>
      </el-form-item>
      <el-form-item label="客户基础信息表">
        <el-upload :auto-upload="false" :limit="1" accept=".xlsx" :disabled="loading" @change="onCustomerChange">
          <el-button :disabled="loading">选择文件</el-button>
        </el-upload>
      </el-form-item>
      <el-form-item label="雪茄分档明细表">
        <el-upload :auto-upload="false" :limit="1" accept=".xlsx" :disabled="loading" @change="onScoringChange">
          <el-button :disabled="loading">选择文件</el-button>
        </el-upload>
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="remark" type="textarea" :disabled="loading" />
      </el-form-item>
      <el-button type="primary" :loading="loading" :disabled="loading" @click="submit">
        上传并设为当前季度数据
      </el-button>
    </el-form>

    <section v-if="loading || progress > 0" class="progress-panel">
      <div class="progress-header">
        <strong>{{ currentTitle }}</strong>
        <span>{{ currentDescription }}</span>
      </div>
      <el-progress :percentage="progress" :status="progress === 100 ? 'success' : undefined" />
      <el-steps :active="activeStep" finish-status="success" simple>
        <el-step title="上传解析" />
        <el-step title="确认入库" />
        <el-step title="设为当季" />
      </el-steps>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { http } from '../api/http'

const router = useRouter()
const year = ref(new Date().getFullYear())
const quarter = ref(1)
const remark = ref('')
const customer = ref<File | null>(null)
const scoring = ref<File | null>(null)
const loading = ref(false)
const progress = ref(0)
const activeStep = ref(0)
const stage = ref<'idle' | 'uploading' | 'parsing' | 'confirming' | 'publishing' | 'done'>('idle')
let stageTimer: number | undefined

const stageText = {
  idle: ['等待上传', '请选择两份 Excel 后开始处理'],
  uploading: ['正在上传文件', '浏览器正在把两份 Excel 发送到服务器'],
  parsing: ['正在解析和校验 Excel', '服务器正在读取表头、校验重复编码、计算分档预览'],
  confirming: ['正在确认入库', '服务器正在写入客户快照、雪茄明细和校验结果'],
  publishing: ['正在设为当前季度数据', '服务器正在切换当前季度版本'],
  done: ['处理完成', '即将进入上传结果预览']
} as const

const currentTitle = computed(() => stageText[stage.value][0])
const currentDescription = computed(() => stageText[stage.value][1])

function onCustomerChange(file: any) {
  customer.value = file.raw
}

function onScoringChange(file: any) {
  scoring.value = file.raw
}

function startStage(nextStage: typeof stage.value, step: number, floor: number, ceiling: number) {
  stage.value = nextStage
  activeStep.value = step
  progress.value = Math.max(progress.value, floor)
  window.clearInterval(stageTimer)
  stageTimer = window.setInterval(() => {
    if (progress.value < ceiling) progress.value += 1
  }, 900)
}

function stopStageTimer() {
  window.clearInterval(stageTimer)
  stageTimer = undefined
}

async function submit() {
  if (!customer.value || !scoring.value) {
    ElMessage.warning('请先选择客户基础信息表和雪茄分档明细表')
    return
  }
  const fd = new FormData()
  fd.append('year', String(year.value))
  fd.append('quarter', String(quarter.value))
  fd.append('customerFile', customer.value)
  fd.append('scoringFile', scoring.value)
  fd.append('remark', remark.value)
  fd.append('autoActivate', 'false')

  loading.value = true
  progress.value = 0
  let batchId = ''
  try {
    startStage('uploading', 0, 0, 34)
    const batch: any = await http.post('/import-batches', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress(event) {
        if (!event.total) return
        const uploaded = Math.round((event.loaded / event.total) * 35)
        progress.value = Math.max(progress.value, Math.min(uploaded, 35))
        if (event.loaded >= event.total) startStage('parsing', 0, 35, 55)
      }
    })
    batchId = batch.id
    progress.value = 58

    startStage('confirming', 1, 60, 84)
    await http.post(`/import-batches/${batchId}/confirm`)
    progress.value = 86

    startStage('publishing', 2, 88, 96)
    await http.post(`/import-batches/${batchId}/publish`)
    stopStageTimer()
    stage.value = 'done'
    activeStep.value = 3
    progress.value = 100
    router.push(`/import-batches/${batchId}/preview`)
  } finally {
    stopStageTimer()
    loading.value = false
  }
}
</script>

<style scoped>
.import-form {
  max-width: 720px;
}

.progress-panel {
  max-width: 720px;
  margin-top: 24px;
  display: grid;
  gap: 14px;
}

.progress-header {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: #303133;
}

.progress-header span {
  color: #606266;
  font-size: 13px;
}
</style>
