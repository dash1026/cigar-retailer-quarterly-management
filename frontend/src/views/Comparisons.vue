<template>
  <div class="page">
    <div class="toolbar">
      <el-input v-model="base" placeholder="基准季度 2026-Q1" style="width: 170px" />
      <el-input v-model="cmp" placeholder="对比季度 2026-Q2" style="width: 170px" />
      <el-select v-model="change" clearable placeholder="变化类型" style="width: 210px">
        <el-option label="普通终端 -> 规模终端" value="普通终端 -> 规模终端" />
        <el-option label="规模终端 -> 普通终端" value="规模终端 -> 普通终端" />
        <el-option label="本季度新增" value="本季度新增" />
        <el-option label="本季度流失" value="本季度流失" />
      </el-select>
      <el-button @click="load">比较</el-button>
      <el-button @click="exportData">导出</el-button>
    </div>
    <el-table :data="rows" height="620">
      <el-table-column prop="customer_code" label="客户编码" fixed />
      <el-table-column prop="compare_customer_name" label="客户名称" min-width="220" />
      <el-table-column prop="base_purchase_quantity" label="基准购进量" />
      <el-table-column prop="compare_purchase_quantity" label="对比购进量" />
      <el-table-column prop="terminal_type_change" label="终端变化" min-width="180" />
      <el-table-column prop="final_score_delta" label="得分变化" />
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { http } from '../api/http'
import { downloadXlsx } from '../api/download'

const base = ref('')
const cmp = ref('')
const change = ref('')
const rows = ref<any[]>([])

function params() {
  return {
    base_period: base.value,
    compare_period: cmp.value,
    change_type: change.value || undefined
  }
}

async function load() {
  const r: any = await http.get('/comparisons/terminal-type', { params: params() })
  rows.value = r.items
}

async function exportData() {
  await downloadXlsx('/comparisons/export', params(), `季度比较_${base.value}_${cmp.value}.xlsx`)
}
</script>
