<template><div class="page"><el-tabs><el-tab-pane label="审计日志"><el-table :data="audit"><el-table-column prop="createdAt" label="时间"/><el-table-column prop="action" label="操作"/><el-table-column prop="result" label="结果"/></el-table></el-tab-pane><el-tab-pane label="登录日志"><el-table :data="login"><el-table-column prop="createdAt" label="时间"/><el-table-column prop="username" label="用户"/><el-table-column prop="success" label="成功"/><el-table-column prop="failureReason" label="失败原因"/></el-table></el-tab-pane></el-tabs></div></template>
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { http } from '../api/http'
const audit = ref<any[]>([])
const login = ref<any[]>([])
onMounted(async () => { audit.value = await http.get('/audit-logs'); login.value = await http.get('/login-logs') })
</script>
