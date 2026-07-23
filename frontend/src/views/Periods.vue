<template><div class="page"><div class="toolbar"><el-input-number v-model="year" :min="2000" :max="2100"/><el-select v-model="quarter" style="width:120px"><el-option v-for="q in [1,2,3,4]" :key="q" :label="'Q'+q" :value="q"/></el-select><el-button type="primary" @click="create">创建</el-button></div><el-table :data="rows"><el-table-column prop="periodCode" label="季度"/><el-table-column prop="startDate" label="开始"/><el-table-column prop="endDate" label="结束"/><el-table-column prop="status" label="状态"/></el-table></div></template>
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { http } from '../api/http'
const year = ref(new Date().getFullYear())
const quarter = ref(1)
const rows = ref<any[]>([])
async function load() { rows.value = await http.get('/periods') }
async function create() { await http.post('/periods', { year: year.value, quarter: quarter.value }); await load() }
onMounted(load)
</script>
