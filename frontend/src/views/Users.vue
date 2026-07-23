<template><div class="page"><el-table :data="rows"><el-table-column prop="username" label="用户名"/><el-table-column prop="displayName" label="姓名"/><el-table-column prop="roles" label="角色"/><el-table-column prop="isActive" label="启用"/></el-table></div></template>
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { http } from '../api/http'
const rows = ref<any[]>([])
onMounted(async () => { rows.value = await http.get('/users') })
</script>
