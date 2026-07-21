<template>
  <div class="scanner">
    <div class="card card-gold">
      <div class="card-header">
        <span class="card-title">🔍 信号扫描</span>
      </div>

      <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap; margin-bottom:16px">
        <label style="font-size:0.85rem; color:var(--text-secondary)">扫描范围:</label>
        <button
          v-for="opt in ['自选股', '扩展扫描']" :key="opt"
          class="btn"
          :class="scanType === opt ? 'btn-primary' : 'btn-secondary'"
          @click="scanType = opt"
        >{{ opt }}</button>

        <label style="font-size:0.85rem; color:var(--text-secondary); margin-left:16px">最低评分:</label>
        <input class="input" type="number" v-model.number="minScore" min="1" max="10" style="width:70px" />

        <button class="btn btn-primary" @click="doScan" :disabled="scanning">
          {{ scanning ? '扫描中...' : '🚀 开始扫描' }}
        </button>
      </div>

      <div v-if="scanning" class="spinner"></div>

      <!-- 结果 -->
      <div v-if="results.length > 0 && !scanning">
        <div class="alert alert-success" style="margin-bottom:12px">
          扫描完成，共 <strong>{{ results.length }}</strong> 只有效买入信号
        </div>
        <table class="data-table">
          <thead>
            <tr><th>代码</th><th>名称</th><th>现价</th><th>涨跌</th><th>评分</th><th>信号标签</th><th>行业</th></tr>
          </thead>
          <tbody>
            <tr v-for="r in results" :key="r.code">
              <td><span class="tag tag-blue">{{ r.code }}</span></td>
              <td>{{ r.name }}</td>
              <td>{{ r.close }}</td>
              <td>
                <span :class="r.pct_chg >= 0 ? 'tag tag-green' : 'tag tag-red'">
                  {{ r.pct_chg >= 0 ? '+' : '' }}{{ r.pct_chg }}%
                </span>
              </td>
              <td>
                <span class="tag tag-gold" style="font-size:0.9rem;font-weight:700">{{ r.buy_score }}</span>
              </td>
              <td>
                <span v-for="t in r.tags" :key="t" class="tag tag-green">{{ t }}</span>
              </td>
              <td>{{ r.industry }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="results.length === 0 && !scanning" class="empty-state">
        <div class="icon">🔍</div>
        <p>点击「开始扫描」查看买入信号</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import api from '../api/index.js'

const scanType = ref('自选股')
const minScore = ref(3)
const scanning = ref(false)
const results = ref([])

const doScan = async () => {
  scanning.value = true
  results.value = []
  try {
    const res = await api.scanWatchlist([], minScore.value)
    const data = res.data || []
    results.value = data.map(c => ({
      code: c.symbol,
      name: c.name,
      close: c.close?.toFixed(2),
      pct_chg: c.pct_chg?.toFixed(1),
      buy_score: c.signals?.buy_score || 0,
      tags: parseTags(c.signals),
      industry: c.industry || '',
    }))
  } catch (e) {
    console.error('扫描失败', e)
  } finally {
    scanning.value = false
  }
}

const parseTags = (s) => {
  if (!s) return []
  const tags = []
  if (s.ma_golden_cross) tags.push('均线金叉')
  if (s.macd_golden_cross) tags.push('MACD金叉')
  if (s.kdj_golden_cross) tags.push('KDJ金叉')
  if (s.volume_breakout) tags.push('放量')
  if (s.ma_bullish) tags.push('多头')
  if (s.rsi_oversold) tags.push('超卖')
  if (s.strong_buy) tags.push('🔥强买')
  return tags
}
</script>
