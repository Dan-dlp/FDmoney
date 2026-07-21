<template>
  <div class="dashboard">
    <!-- 市场快照 -->
    <div class="card card-gold">
      <div class="card-header">
        <span class="card-title">📊 市场实时快照</span>
        <button class="btn btn-secondary" @click="refreshSnapshot" :disabled="loading">刷新</button>
      </div>

      <div class="metrics-row" v-if="snapshot">
        <div class="metric">
          <div class="metric-value gold">{{ snapshot.zt_count ?? '—' }}</div>
          <div class="metric-label">涨停数</div>
        </div>
        <div class="metric">
          <div class="metric-value" :class="snapshot.fail_rate > 0.3 ? 'red' : 'green'">
            {{ fmtPct(snapshot.fail_rate) }}
          </div>
          <div class="metric-label">炸板率</div>
        </div>
        <div class="metric">
          <div class="metric-value blue">{{ snapshot.max_board ?? '—' }}</div>
          <div class="metric-label">最高连板</div>
        </div>
        <div class="metric">
          <div class="metric-value green">{{ fmtPct(snapshot.promotion_rate) }}</div>
          <div class="metric-label">晋级率</div>
        </div>
      </div>
      <div v-else class="empty-state"><div class="spinner"></div></div>
    </div>

    <!-- K线图 + 连板分布 -->
    <div style="display:grid;grid-template-columns:2fr 1fr;gap:16px">
      <KLineChart :code="activeCode" :key="activeCode" />
      <div>
        <MarketHeatmap :boardDist="boardDist" />
        <!-- 自选股列表 -->
        <div class="card" style="margin-top:16px">
          <div class="card-header"><span class="card-title">⭐ 快速切换</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:4px">
            <button v-for="s in watchlist" :key="s" class="btn"
              :class="activeCode === s ? 'btn-primary' : 'btn-secondary'"
              style="padding:4px 10px;font-size:0.75rem"
              @click="activeCode = s">
              {{ s }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 自选股行情表 -->
    <div class="card" style="margin-top:16px">
      <div class="card-header"><span class="card-title">⭐ 自选股实时行情</span></div>
      <div v-if="quotes.length > 0">
        <table class="data-table">
          <thead>
            <tr><th>代码</th><th>名称</th><th>现价</th><th>涨跌</th><th>PE</th><th>换手率</th><th>市值(亿)</th></tr>
          </thead>
          <tbody>
            <tr v-for="q in quotes" :key="q.code" style="cursor:pointer" @click="activeCode = q.code"
              :style="activeCode === q.code ? 'background:rgba(212,168,67,0.08)' : ''">
              <td><span class="tag tag-blue">{{ q.code }}</span></td>
              <td>{{ q.name }}</td>
              <td>{{ q.price?.toFixed(2) }}</td>
              <td><span :class="q.change_pct >= 0 ? 'tag tag-green' : 'tag tag-red'">{{ q.change_pct != null ? (q.change_pct >= 0 ? '+' : '') + q.change_pct.toFixed(2) + '%' : '—' }}</span></td>
              <td>{{ q.pe_ttm?.toFixed(1) || '—' }}</td>
              <td>{{ q.turnover_rate?.toFixed(2) || '—' }}%</td>
              <td>{{ q.total_mv?.toFixed(0) || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else class="empty-state"><div class="spinner"></div></div>
    </div>

    <!-- 涨停池 -->
    <div class="card" v-if="ztPool.length > 0">
      <div class="card-header"><span class="card-title">🔥 今日涨停池</span></div>
      <table class="data-table">
        <thead><tr><th>名称</th><th>代码</th><th>涨幅</th><th>连板</th><th>封单(万)</th><th>概念</th></tr></thead>
        <tbody>
          <tr v-for="s in ztPool.slice(0, 8)" :key="s.code">
            <td>{{ s.name }}</td>
            <td><span class="tag tag-gold">{{ s.code }}</span></td>
            <td><span class="tag tag-red">{{ s.pct?.toFixed(1) }}%</span></td>
            <td>{{ s.boards }}</td>
            <td>{{ (s.fd_amount / 10000)?.toFixed(0) || '—' }}</td>
            <td>{{ s.reason?.slice(0, 20) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api/index.js'
import KLineChart from '../components/KLineChart.vue'
import MarketHeatmap from '../components/MarketHeatmap.vue'

const loading = ref(false)
const snapshot = ref(null)
const quotes = ref([])
const ztPool = ref([])
const boardDist = ref({})
const activeCode = ref('600519')
const watchlist = ref(['600519', '000001', '300750', '000858', '601318'])

const fmtPct = (v) => v != null ? (v * 100).toFixed(0) + '%' : '—'

const refreshSnapshot = () => {
  loading.value = true
  Promise.all([
    api.getMarketSnapshot().then(r => snapshot.value = r.data).catch(() => {}),
    api.getLimitUpPool().then(r => {
      ztPool.value = (r.data || []).map(s => ({ name: s.n, code: s.c, pct: s.p, boards: s.lbc, fd_amount: s.fbt, reason: s.hybk }))
    }).catch(() => {}),
    api.getWatchlistQuotes().then(r => { quotes.value = (r.data || []) }).catch(() => {}),
    api.getSentimentChart().then(r => { boardDist.value = r.data?.board_dist || {} }).catch(() => {}),
  ]).finally(() => loading.value = false)
}

onMounted(refreshSnapshot)
</script>
