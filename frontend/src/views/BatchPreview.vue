<template>
  <div class="page">
    <div class="toolbar">
      <el-tag v-if="batch.isCurrent" type="success">当前季度数据</el-tag>
      <el-tag v-else type="info">历史导入记录</el-tag>
      <el-button @click="$router.push('/records')">查看季度明细</el-button>
    </div>
    <el-descriptions :column="3" border>
      <el-descriptions-item label="季度">{{ batch.periodCode }}</el-descriptions-item>
      <el-descriptions-item label="处理状态">{{ batch.status }}</el-descriptions-item>
      <el-descriptions-item label="有效明细">{{ batch.totalRows }}</el-descriptions-item>
      <el-descriptions-item label="成功">{{ batch.successRows }}</el-descriptions-item>
      <el-descriptions-item label="警告">{{ batch.warningRows }}</el-descriptions-item>
      <el-descriptions-item label="失败">{{ batch.failedRows }}</el-descriptions-item>
      <el-descriptions-item label="客户基础表">{{ batch.customerFileOriginalName }}</el-descriptions-item>
      <el-descriptions-item label="雪茄明细表">{{ batch.scoringFileOriginalName }}</el-descriptions-item>
    </el-descriptions>

    <h3>上传结果前 50 条</h3>
    <el-table :data="preview" height="360">
      <el-table-column prop="customer_code" label="客户编码" fixed />
      <el-table-column prop="customer_name" label="客户名称" min-width="220" />
      <el-table-column prop="terminal_type" label="终端类型" />
      <el-table-column prop="final_score" label="最终得分" />
      <el-table-column prop="validation_status" label="校验" />
    </el-table>

    <h3>异常</h3>
    <el-table :data="errors">
      <el-table-column prop="row" label="行号" />
      <el-table-column prop="status" label="状态" />
      <el-table-column prop="message" label="说明" min-width="260" />
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { http } from '../api/http'

const route = useRoute()
const batch = ref<any>({})
const preview = ref<any[]>([])
const errors = ref<any[]>([])

async function load() {
  const r: any = await http.get(`/import-batches/${route.params.id}/preview`)
  batch.value = r.batch
  preview.value = r.previewRows
  errors.value = r.errors
}

onMounted(load)
</script>
