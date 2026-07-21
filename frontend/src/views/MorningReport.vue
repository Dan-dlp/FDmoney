<template>
  <div class="morning-report">
    <div class="card card-gold">
      <div class="card-header">
        <span class="card-title">🌅 早盘报告</span>
        <button class="btn btn-primary" @click="generate" :disabled="generating">
          {{ generating ? '生成中...' : '📝 生成报告' }}
        </button>
      </div>

      <div v-if="generating" class="spinner"></div>

      <div v-if="report && !generating" class="report-content">
        <div class="metrics-row">
          <div class="metric">
            <div class="metric-value gold">{{ report.market_sentiment?.zt_count ?? '—' }}</div>
            <div class="metric-label">涨停数</div>
          </div>
          <div class="metric">
            <div class="metric-value" :class="report.market_sentiment?.fail_rate > 0.3 ? 'red' : 'green'">
              {{ fmtPct(report.market_sentiment?.fail_rate) }}
            </div>
            <div class="metric-label">炸板率</div>
          </div>
          <div class="metric">
            <div class="metric-value blue">{{ report.market_sentiment?.max_board ?? '—' }}</div>
            <div class="metric-label">最高连板</div>
          </div>
        </div>

        <h2>⭐ 自选股信号</h2>
        <table class="data-table" v-if="report.watchlist_signals?.length">
          <thead><tr><th>代码</th><th>名称</th><th>价格</th><th>涨跌</th><th>评分</th><th>信号</th></tr></thead>
          <tbody>
            <tr v-for="c in report.watchlist_signals" :key="c.symbol">
              <td><span class="tag tag-blue">{{ c.symbol }}</span></td>
              <td>{{ c.name }}</td>
              <td>{{ c.close?.toFixed(2) }}</td>
              <td><span :class="c.pct_chg >= 0 ? 'tag tag-green' : 'tag tag-red'">{{ c.pct_chg >= 0 ? '+' : '' }}{{ c.pct_chg?.toFixed(1) }}%</span></td>
              <td><span class="tag tag-gold">{{ c.buy_score }}</span></td>
              <td>{{ c.signals?.summary || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <blockquote v-else>暂无信号</blockquote>

        <h2>🔥 全市场买入信号 TOP 10</h2>
        <table class="data-table" v-if="report.market_top_signals?.length">
          <thead><tr><th>代码</th><th>名称</th><th>价格</th><th>涨跌</th><th>评分</th><th>信号</th></tr></thead>
          <tbody>
            <tr v-for="c in report.market_top_signals?.slice(0,10)" :key="c.symbol">
              <td><span class="tag tag-blue">{{ c.symbol }}</span></td>
              <td>{{ c.name }}</td>
              <td>{{ c.close?.toFixed(2) }}</td>
              <td><span :class="c.pct_chg >= 0 ? 'tag tag-green' : 'tag tag-red'">{{ c.pct_chg >= 0 ? '+' : '' }}{{ c.pct_chg?.toFixed(1) }}%</span></td>
              <td><span class="tag tag-gold">{{ c.buy_score }}</span></td>
              <td>{{ c.signals?.summary || '—' }}</td>
            </tr>
          </tbody>
        </table>

        <h2>📰 新闻催化</h2>
        <div v-if="report.news_alerts?.length">
          <blockquote v-for="n in report.news_alerts" :key="n.title">
            [{{ n.time }}] <strong>{{ n.name }}</strong>({{ n.code }}): {{ n.title }}
          </blockquote>
        </div>
        <blockquote v-else>暂无相关新闻</blockquote>

        <h2>🎯 操作建议</h2>
        <ul v-if="report.action_plan?.length" style="padding-left:20px;color:var(--text-primary)">
          <li v-for="(plan, i) in report.action_plan" :key="i" style="margin-bottom:6px">{{ plan }}</li>
        </ul>
        <blockquote v-else>观望为主，等待明确信号</blockquote>
      </div>

      <div v-if="!report && !generating" class="empty-state">
        <div class="icon">🌅</div>
        <p>点击按钮生成今日早盘报告</p>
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
    const res = await api.getMorningReport([])
    report.value = res.data
  } catch (e) {
    console.error('报告生成失败', e)
  } finally {
    generating.value = false
  }
}
</script>
