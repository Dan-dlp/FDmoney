import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'

import Dashboard from './views/Dashboard.vue'
import Scanner from './views/Scanner.vue'
import MorningReport from './views/MorningReport.vue'
import ClosingReport from './views/ClosingReport.vue'
import Settings from './views/Settings.vue'

const routes = [
  { path: '/', name: 'dashboard', component: Dashboard, meta: { title: '仪表盘', icon: '📊' } },
  { path: '/scanner', name: 'scanner', component: Scanner, meta: { title: '信号扫描', icon: '🔍' } },
  { path: '/morning', name: 'morning', component: MorningReport, meta: { title: '早盘报告', icon: '🌅' } },
  { path: '/closing', name: 'closing', component: ClosingReport, meta: { title: '收盘报告', icon: '🌇' } },
  { path: '/settings', name: 'settings', component: Settings, meta: { title: '设置', icon: '⚙️' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

const app = createApp(App)
app.use(router)
app.mount('#app')
