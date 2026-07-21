<template>
  <div class="closing-report">
    <div class="card card-gold">
      <div class="card-header">
        <span class="card-title">🌇 收盘报告</span>
        <button class="btn btn-primary" @click="generate" :disabled="generating">
          {{ generating ? '生成中...' : '📝 生成报告' }}
        </button>
      </div>

      <div v-if="generating" class="spinner"></div>

      <div v-if="report && !generating" class="report-content">
        <h2>📊 市场概况</h2>
        <div class="metrics-row">
          <div class="metric">
            <div class="metric-value gold">{{ report.market_snapshot?.zt_count ?? '—' }}</div>
            <div class="metric-label">涨停数</div>
          </div>
          <div class="metric">
            <div class="metric-value" :class="report.market_snapshot?.fail_rate > 0.3 ? 'red' : 'green'">
              {{ fmtPct(report.market_snapshot?.fail_rate) }}
            </div>
            <div class="metric-label">炸板率</div>
          </div>
          <div class="metric">
            <div class="metric-value blue">{{ report.market_snapshot?.max_board ?? '—' }}</div>
            <div class="metric-label">最高连板</div>
          </div>
        </div>

        <h2>🏭 板块表现</h2>
        <table class="data-table" v-if="report.sector_performance?.length">
          <thead><tr><th>板块</th><th>涨跌</th></tr></thead>
          <tbody>
            <tr v-for="s in report.sector_performance?.slice(0,10)" :key="s.name">
              <td>{{ s.name }}</td>
              <td><span :class="s.pct >= 0 ? 'tag tag-green' : 'tag tag-red'">{{ s.pct >= 0 ? '+' : '' }}{{ s.pct?.toFixed(1) }}%</span></td>
            </tr>
          </tbody>
        </table>

        <h2>💰 自选股收益</h2>
        <table class="data-table" v-if="report.watchlist_pnl?.length">
          <thead><tr><th>代码</th><th>名称</th><th>今日涨跌</th></tr></thead>
          <tbody>
            <tr v-for="w in report.watchlist_pnl" :key="w.code">
              <td><span class="tag tag-blue">{{ w.code }}</span></td>
              <td>{{ w.name }}</td>
              <td><span :class="w.pnl >= 0 ? 'tag tag-green' : 'tag tag-red'">{{ w.pnl >= 0 ? '+' : '' }}{{ w.pnl?.toFixed(2) }}%</span></td>
            </tr>
          </tbody>
        </table>

        <h2>👀 次日关注</h2>
        <table class="data-table" v-if="report.next_day_focus?.length">
          <thead><tr><th>代码</th><th>名称</th><th>关注理由</th></tr></thead>
          <tbody>
            <tr v-for="f in report.next_day_focus?.slice(0,10)" :key="f.code">
              <td><span class="tag tag-gold">{{ f.code }}</span></td>
              <td>{{ f.name }}</td>
              <td>{{ f.reason }}</td>
            </tr>
          </tbody>
        </table>

        <h2>🔧 策略笔记</h2>
        <ul v-if="report.strategy_notes?.length" style="padding-left:20px;color:var(--text-primary)">
          <li v-for="(n, i) in report.strategy_notes" :key="i" style="margin-bottom:6px">{{ n }}</li>
        </ul>
        <blockquote v-else>无特别记录</blockquote>
      </div>

      <div v-if="!report && !generating" class="empty-state">
        <div class="icon">🌇</div>
        <p>点击按钮生成今日收盘报告</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import api from '../api/index.js'

const report = ref(null)
const generating = ref(false)
const fmtPct = (v) => v != null ? (v * 100).toFixed(0) + '%' : '—'

const generate = async () => {
  generating.value = true
  try {
    const res = await api.getClosingReport([])
    report.value = res.data
  } catch (e) {
    console.error('报告生成失败', e)
  } finally {
    generating.value = false
  }
}
</script>
