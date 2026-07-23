<template>
  <div class="page">
    <div class="toolbar">
      <el-button type="primary" @click="$router.push('/import-batches/new')">上传季度数据</el-button>
    </div>
    <el-table :data="rows">
      <el-table-column prop="periodCode" label="季度" min-width="110" />
      <el-table-column prop="batchNumber" label="上传记录" min-width="220" />
      <el-table-column prop="status" label="处理状态" min-width="120" />
      <el-table-column label="当前数据" min-width="100">
        <template #default="{ row }">
          <el-tag v-if="row.isCurrent" type="success">是</el-tag>
          <el-tag v-else type="info">否</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="totalRows" label="有效明细" />
      <el-table-column prop="warningRows" label="警告" />
      <el-table-column prop="failedRows" label="失败" />
      <el-table-column label="操作" min-width="140">
        <template #default="{ row }">
          <el-button link @click="$router.push(`/import-batches/${row.id}/preview`)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { http } from '../api/http'

const rows = ref<any[]>([])

async function load() {
  const r: any = await http.get('/import-batches')
  rows.value = r.items
}

onMounted(load)
</script>
