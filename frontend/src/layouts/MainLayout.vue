<template>
  <el-container style="min-height:100vh">
    <el-aside width="236px" style="background:#182230;color:white">
      <div style="padding:18px;font-weight:700">雪茄分档管理</div>
      <el-menu router background-color="#182230" text-color="#d0d5dd" active-text-color="#fff">
        <el-menu-item index="/dashboard">仪表盘</el-menu-item><el-menu-item index="/periods">季度管理</el-menu-item>
        <el-menu-item index="/import-batches">数据导入</el-menu-item><el-menu-item index="/records">季度明细</el-menu-item>
        <el-menu-item index="/retailers">零售户档案</el-menu-item><el-menu-item index="/comparisons">季度比较</el-menu-item>
        <el-menu-item index="/users">用户管理</el-menu-item><el-menu-item index="/audit-logs">审计日志</el-menu-item>
      </el-menu>
    </el-aside>
    <el-container><el-header style="background:#fff;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #e5e7eb"><span>雪茄零售户季度分档数据管理系统</span><el-button @click="logout">退出</el-button></el-header><el-main><router-view /></el-main></el-container>
  </el-container>
</template>
<script setup lang="ts">
import { useRouter } from 'vue-router'; import { useAuthStore } from '../stores/auth'
const router=useRouter(); const auth=useAuthStore(); async function logout(){await auth.logout(); router.push('/login')}
</script>
