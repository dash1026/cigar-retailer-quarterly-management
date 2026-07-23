<template>
  <div class="page">
    <div class="toolbar">
      <el-input v-model="q" placeholder="编码或名称" style="width: 220px" />
      <el-button @click="load">查询</el-button>
      <el-button @click="exportData">导出</el-button>
    </div>
    <el-table :data="rows" height="620">
      <el-table-column prop="customerCode" label="客户编码" fixed min-width="140" />
      <el-table-column prop="currentCustomerName" label="客户名称" fixed min-width="240" />
      <el-table-column prop="marketDepartment" label="市场部" min-width="190" />
      <el-table-column prop="currentDepartmentName" label="所属部门" min-width="160" />
      <el-table-column prop="currentMarketingRoute" label="所属营销线路" min-width="180" />
      <el-table-column prop="currentCreditGrade" label="客户信用等级" min-width="130" />
      <el-table-column prop="fourIndicatorScoreTotal" label="四项指标合计" min-width="130" />
      <el-table-column prop="businessWeightedScore" label="经营能力得分(60%)" min-width="170" />
      <el-table-column prop="integrityScore" label="诚信等级得分" min-width="130" />
      <el-table-column prop="finalScore" label="最终得分" min-width="120" />
      <el-table-column prop="currentCigarGrade" label="雪茄当前档位" min-width="130" />
      <el-table-column prop="customerBaseMatchStatus" label="客户基础信息匹配状态" min-width="190" />
      <el-table-column prop="latestPeriodCode" label="最新季度" min-width="110" />
      <el-table-column fixed="right" label="操作" width="80">
        <template #default="{ row }">
          <el-button link @click="$router.push(`/retailers/${row.id}`)">历史</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { http } from '../api/http'
import { downloadXlsx } from '../api/download'

const q = ref('')
const rows = ref<any[]>([])

function params() {
  return { q: q.value || undefined }
}

async function load() {
  const r: any = await http.get('/retailers', { params: params() })
  rows.value = r.items
}

async function exportData() {
  await downloadXlsx('/retailers/export', params(), '零售户档案_导出.xlsx')
}

onMounted(load)
</script>
