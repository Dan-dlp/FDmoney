<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="logo">
        <span class="logo-icon">💰</span>
        <span class="logo-text">FD<span class="gold">money</span></span>
      </div>
      <nav>
        <router-link
          v-for="r in navRoutes"
          :key="r.name"
          :to="r.path"
          class="nav-item"
          active-class="nav-active"
        >
          <span class="nav-icon">{{ r.meta.icon }}</span>
          <span>{{ r.meta.title }}</span>
        </router-link>
      </nav>
      <div class="sidebar-footer">
        <div class="status-dot online"></div>
        <span class="status-text">v0.3.0 · LIVE</span>
      </div>
    </aside>

    <main class="main-content">
      <header class="topbar">
        <h1>{{ currentTitle }}</h1>
        <div class="topbar-right">
          <span class="clock">{{ now }}</span>
        </div>
      </header>
      <div class="page-content">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const now = ref('')

let timer
onMounted(() => {
  timer = setInterval(() => {
    now.value = new Date().toLocaleString('zh-CN', {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    })
  }, 1000)
})
onUnmounted(() => clearInterval(timer))

const navRoutes = router.options.routes
const currentTitle = computed(() => router.currentRoute.value.meta?.title || 'FDmoney')
</script>
