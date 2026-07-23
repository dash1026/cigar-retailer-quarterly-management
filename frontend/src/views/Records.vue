<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="q.year" clearable placeholder="年度" style="width: 120px">
        <el-option v-for="year in yearOptions" :key="year" :label="year + ' 年'" :value="year" />
      </el-select>
      <el-select v-model="q.quarter" clearable placeholder="季度" style="width: 120px">
        <el-option v-for="item in [1, 2, 3, 4]" :key="item" :label="'第 ' + item + ' 季度'" :value="item" />
      </el-select>
      <el-input v-model="q.customer_code" placeholder="客户编码" style="width: 160px" />
      <el-input v-model="q.customer_name" placeholder="客户名称" style="width: 180px" />
      <el-select v-model="q.market_department" clearable filterable placeholder="市场部" style="width: 240px">
        <el-option v-for="item in marketDepartmentOptions" :key="item" :label="item" :value="item" />
      </el-select>
      <el-select v-model="q.terminal_type" clearable placeholder="终端类型" style="width: 140px">
        <el-option label="普通终端" value="普通终端" />
        <el-option label="规模终端" value="规模终端" />
      </el-select>
      <el-button @click="search">查询</el-button>
      <el-button @click="exportData">导出</el-button>
    </div>
    <div class="record-count">共 {{ total }} 条数据，每页 {{ pageSize }} 条</div>
    <el-table :data="rows" height="620">
      <el-table-column
        v-for="column in resultColumns"
        :key="column.prop"
        :prop="column.prop"
        :label="column.label"
        :fixed="column.fixed"
        :min-width="column.width"
      />
    </el-table>
    <div class="pagination">
      <el-pagination
        v-model:current-page="pageNum"
        :page-size="pageSize"
        :total="total"
        layout="prev, pager, next, jumper"
        @current-change="load"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { http } from '../api/http'
import { downloadXlsx } from '../api/download'

const q = reactive<any>({})
const rows = ref<any[]>([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = 200
const yearOptions = Array.from({ length: 15 }, (_, index) => 2026 + index)
const marketDepartmentOptions = ref<string[]>([])
const resultColumns = [
  { prop: 'execution_date', label: '执行日期', width: 120 },
  { prop: 'previous_grading_date', label: '上次测档日期', width: 130 },
  { prop: 'customer_code', label: '客户编码', width: 140, fixed: true },
  { prop: 'customer_name', label: '客户名称', width: 240, fixed: true },
  { prop: 'market_department', label: '市场部', width: 190 },
  { prop: 'department_name', label: '所属部门', width: 160 },
  { prop: 'marketing_route', label: '所属营销线路', width: 180 },
  { prop: 'original_total_score', label: '总得分', width: 110 },
  { prop: 'calculated_cigar_grade', label: '雪茄测算档位', width: 130 },
  { prop: 'current_cigarette_grade', label: '当前卷烟档位', width: 130 },
  { prop: 'current_cigar_grade', label: '雪茄当前档位', width: 130 },
  { prop: 'previous_cigar_grade', label: '雪茄上次档位', width: 130 },
  { prop: 'purchase_quantity', label: '购进量', width: 110 },
  { prop: 'purchase_quantity_score', label: '指标得分', width: 110 },
  { prop: 'tasting_area', label: '品鉴区面积', width: 120 },
  { prop: 'tasting_area_score', label: '指标得分', width: 110 },
  { prop: 'domestic_mid_high_purchase_amount', label: '国产中高端雪茄烟购进金额', width: 220 },
  { prop: 'domestic_mid_high_amount_score', label: '指标得分', width: 110 },
  { prop: 'operating_specification_count', label: '经营规格数', width: 120 },
  { prop: 'operating_specification_score', label: '指标得分', width: 110 },
  { prop: 'display_area', label: '陈列区面积', width: 120 },
  { prop: 'display_area_score', label: '指标得分', width: 110 },
  { prop: 'has_display_area', label: '是否具有展示区', width: 150 },
  { prop: 'has_display_area_score', label: '指标得分', width: 110 },
  { prop: 'storage_facility', label: '储养设施', width: 110 },
  { prop: 'storage_facility_score', label: '指标得分', width: 110 },
  { prop: 'purchase_amount', label: '购进金额', width: 130 },
  { prop: 'purchase_amount_score', label: '指标得分', width: 110 },
  { prop: 'professional_ability', label: '专业经营能力', width: 140 },
  { prop: 'professional_ability_score', label: '指标得分', width: 110 },
  { prop: 'credit_grade_snapshot', label: '客户信用等级', width: 130 },
  { prop: 'integrity_score', label: '诚信等级得分', width: 130 },
  { prop: 'four_indicator_score_total', label: '四项指标合计', width: 130 },
  { prop: 'business_weighted_score', label: '经营能力得分(60%)', width: 170 },
  { prop: 'final_score', label: '最终得分', width: 120 },
  { prop: 'customer_base_match_status', label: '客户基础信息匹配状态', width: 190 },
  { prop: 'terminal_type', label: '终端类型', width: 120 },
  { prop: 'year', label: '年份', width: 90 },
  { prop: 'quarter', label: '季度', width: 90 }
]

function filterParams() {
  return {
    year: q.year || undefined,
    quarter: q.quarter || undefined,
    customer_code: q.customer_code || undefined,
    customer_name: q.customer_name || undefined,
    market_department: q.market_department || undefined,
    terminal_type: q.terminal_type || undefined
  }
}

async function load() {
  const r: any = await http.get('/cigar-records', {
    params: { ...filterParams(), page_num: pageNum.value, pageSize }
  })
  rows.value = r.items
  total.value = r.total
}

async function loadFilterOptions() {
  const options: any = await http.get('/cigar-records/filter-options')
  marketDepartmentOptions.value = options.marketDepartments
}

function search() {
  pageNum.value = 1
  load()
}

async function exportData() {
  await downloadXlsx('/cigar-records/export', filterParams(), '季度明细_导出.xlsx')
}

onMounted(() => Promise.all([load(), loadFilterOptions()]))
</script>

<style scoped>
.record-count {
  margin: 10px 0;
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}
</style>
