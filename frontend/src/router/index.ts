import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import MainLayout from '../layouts/MainLayout.vue'
import Login from '../views/Login.vue'
import Dashboard from '../views/Dashboard.vue'
import Periods from '../views/Periods.vue'
import ImportBatches from '../views/ImportBatches.vue'
import NewImportBatch from '../views/NewImportBatch.vue'
import BatchPreview from '../views/BatchPreview.vue'
import Records from '../views/Records.vue'
import Retailers from '../views/Retailers.vue'
import RetailerDetail from '../views/RetailerDetail.vue'
import Comparisons from '../views/Comparisons.vue'
import Users from '../views/Users.vue'
import AuditLogs from '../views/AuditLogs.vue'
import Profile from '../views/Profile.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Login },
    { path: '/', redirect: '/dashboard', component: MainLayout, children: [
      { path: 'dashboard', component: Dashboard },
      { path: 'periods', component: Periods },
      { path: 'import-batches', component: ImportBatches },
      { path: 'import-batches/new', component: NewImportBatch },
      { path: 'import-batches/:id', component: BatchPreview },
      { path: 'import-batches/:id/preview', component: BatchPreview },
      { path: 'records', component: Records },
      { path: 'records/:id', component: Records },
      { path: 'retailers', component: Retailers },
      { path: 'retailers/:id', component: RetailerDetail },
      { path: 'comparisons', component: Comparisons },
      { path: 'users', component: Users },
      { path: 'audit-logs', component: AuditLogs },
      { path: 'profile', component: Profile }
    ] }
  ]
})

router.beforeEach(async to => {
  if (to.path === '/login') return true
  const auth = useAuthStore()
  if (!auth.user) {
    try { await auth.load() } catch { return '/login' }
  }
  return true
})

export default router

