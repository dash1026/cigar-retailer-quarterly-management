<template>
  <div class="page">
    <el-table :data="rows">
      <el-table-column prop="periodCode" label="季度" />
      <el-table-column prop="marketDepartment" label="市场部" min-width="190" />
      <el-table-column prop="departmentName" label="所属部门" min-width="160" />
      <el-table-column prop="creditGrade" label="客户信用等级" />
      <el-table-column prop="purchaseQuantity" label="购进量" />
      <el-table-column prop="purchaseAmount" label="购进金额" />
      <el-table-column prop="fourIndicatorScoreTotal" label="四项指标合计" min-width="130" />
      <el-table-column prop="businessWeightedScore" label="经营能力得分(60%)" min-width="170" />
      <el-table-column prop="integrityScore" label="诚信等级得分" min-width="130" />
      <el-table-column prop="finalScore" label="最终得分" />
      <el-table-column prop="terminalType" label="终端" />
      <el-table-column prop="customerBaseMatchStatus" label="匹配状态" min-width="120" />
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { http } from '../api/http'

const rows = ref<any[]>([])
const route = useRoute()

onMounted(async () => {
  rows.value = await http.get(`/retailers/${route.params.id}/history`)
})
</script>
