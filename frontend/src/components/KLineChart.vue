<template>
  <div class="chart-card card card-gold">
    <div class="card-header">
      <span class="card-title">📈 {{ displayName }} K线图</span>
      <div style="display:flex;gap:6px">
        <button v-for="p in periods" :key="p" class="btn btn-secondary" style="padding:4px 10px;font-size:0.75rem"
          :class="{ 'btn-primary': period === p }" @click="period = p; load()">
          {{ p }}
        </button>
        <button class="btn btn-secondary" style="padding:4px 10px;font-size:0.75rem" @click="load">🔄</button>
      </div>
    </div>

    <div v-if="loading" class="spinner"></div>

    <div ref="chartDom" style="width:100%;height:520px" v-show="!loading"></div>

    <!-- 指标摘要 -->
    <div class="metrics-row" v-if="latest && !loading" style="margin-top:12px">
      <div class="metric">
        <div class="metric-value" :class="latest.rsi > 70 ? 'red' : latest.rsi < 30 ? 'green' : 'blue'">
          {{ latest.rsi?.toFixed(1) }}
        </div>
        <div class="metric-label">RSI(14)</div>
      </div>
      <div class="metric">
        <div class="metric-value" :class="latest.macd?.dif > latest.macd?.dea ? 'green' : 'red'">
          {{ latest.macd?.dif?.toFixed(3) }}
        </div>
        <div class="metric-label">MACD DIF</div>
      </div>
      <div class="metric">
        <div class="metric-value gold">{{ latest.kdj?.k?.toFixed(1) }}</div>
        <div class="metric-label">KDJ-K</div>
      </div>
      <div class="metric">
        <div class="metric-value blue">{{ signalsCount }}</div>
        <div class="metric-label">信号数</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import api from '../api/index.js'

const props = defineProps({
  code: { type: String, default: '600519' },
  name: { type: String, default: '' },
})

const chartDom = ref(null)
const loading = ref(false)
const period = ref('6M')
const chartData = ref(null)
const displayName = ref(props.code)
let chart = null

const periods = ['1M', '3M', '6M', '1Y']
const signalsCount = computed(() => chartData.value?.signals?.length || 0)
const latest = computed(() => chartData.value ? {
  rsi: chartData.value.latest_rsi,
  macd: chartData.value.latest_macd,
  kdj: chartData.value.latest_kdj,
} : null)

const periodMap = { '1M': '20250601', '3M': '20250401', '6M': '20250101', '1Y': '20250701' }

const load = async () => {
  loading.value = true
  try {
    const start = periodMap[period.value] || '20250101'
    const res = await api.getKline(props.code, start)
    chartData.value = res.data
    await nextTick()
    renderChart()
  } catch (e) {
    console.error('K线加载失败', e)
  } finally {
    loading.value = false
  }
}

const renderChart = () => {
  if (!chartDom.value || !chartData.value) return

  const d = chartData.value
  if (!d.dates?.length) return

  if (!chart) {
    chart = echarts.init(chartDom.value, 'dark')
  }

  const upColor = '#00c897'
  const downColor = '#e84545'

  // 构造 candlestick 数据: [open, close, low, high]
  const ohlc = d.candles.map((c, i) => [
    c[0], c[2], c[1], c[3],  // open, close, low, high
    i > 0 ? d.candles[i - 1][1] : c[0], // prevClose for color
  ])

  const option = {
    backgroundColor: 'transparent',
    grid: [
      { left: '8%', right: '2%', top: '5%', height: '55%' },
      { left: '8%', right: '2%', top: '68%', height: '12%' },
      { left: '8%', right: '2%', top: '83%', height: '14%' },
    ],
    xAxis: [
      { type: 'category', data: d.dates, gridIndex: 0, axisLine: { lineStyle: { color: '#333' } }, axisLabel: { show: false } },
      { type: 'category', data: d.dates, gridIndex: 1, axisLine: { lineStyle: { color: '#333' } }, axisLabel: { show: false } },
      { type: 'category', data: d.dates, gridIndex: 2, axisLabel: { color: '#666', fontSize: 10, rotate: 30 } },
    ],
    yAxis: [
      { scale: true, gridIndex: 0, axisLine: { lineStyle: { color: '#333' } }, splitLine: { lineStyle: { color: '#1a1a24' } }, axisLabel: { color: '#888' } },
      { gridIndex: 1, axisLine: { lineStyle: { color: '#333' } }, splitLine: { show: false }, axisLabel: { color: '#888', fontSize: 9 } },
      { gridIndex: 2, axisLine: { lineStyle: { color: '#333' } }, splitLine: { show: false }, axisLabel: { color: '#888', fontSize: 9 } },
    ],
    series: [
      {
        name: 'K线', type: 'candlestick', xAxisIndex: 0, yAxisIndex: 0,
        data: ohlc,
        itemStyle: {
          color: upColor, color0: downColor,
          borderColor: upColor, borderColor0: downColor,
        },
      },
      {
        name: 'MA5', type: 'line', xAxisIndex: 0, yAxisIndex: 0,
        data: d.ma?.ma5 || [], smooth: true, symbol: 'none',
        lineStyle: { width: 1, color: '#f0d078' },
      },
      {
        name: 'MA20', type: 'line', xAxisIndex: 0, yAxisIndex: 0,
        data: d.ma?.ma20 || [], smooth: true, symbol: 'none',
        lineStyle: { width: 1.5, color: '#d4a843' },
      },
      {
        name: 'MA60', type: 'line', xAxisIndex: 0, yAxisIndex: 0,
        data: d.ma?.ma60 || [], smooth: true, symbol: 'none',
        lineStyle: { width: 1, color: '#5b9bd5', type: 'dashed' },
      },
      {
        name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1,
        data: ohlc.map((c, i) => {
          const vol = d.candles[i]?.[4] || d.ma.ma5?.[i] || 1
          return { value: vol, itemStyle: { color: c[1] >= (c[4] || c[0]) ? upColor : downColor, opacity: 0.5 } }
        }),
      },
      {
        name: 'MACD', type: 'bar', xAxisIndex: 2, yAxisIndex: 2,
        data: (d.latest_macd ? d.candles.map(() => d.latest_macd.hist) : []),
        itemStyle: {
          color: function (params) {
            const hist = d.candles[params.dataIndex] ? d.latest_macd?.hist || 0 : 0
            return hist >= 0 ? upColor : downColor
          }
        }
      },
    ],
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      backgroundColor: '#1a1a24',
      borderColor: '#333',
      textStyle: { color: '#e8e6e0', fontSize: 12 },
    },
  }

  // 信号标注
  if (d.signals?.length) {
    const buySignals = d.signals.filter(s => s.type.includes('golden') || s.type === 'strong_buy')
    const sellSignals = d.signals.filter(s => s.type.includes('death'))

    if (buySignals.length) {
      option.series.push({
        name: '买入信号', type: 'scatter', xAxisIndex: 0, yAxisIndex: 0,
        data: buySignals.map(s => {
          const idx = d.dates.indexOf(s.date)
          if (idx < 0) return null
          const low = d.candles[idx]?.[2] || 0
          return [idx, low * 0.97]
        }).filter(Boolean),
        symbolSize: 10, symbol: 'triangle',
        itemStyle: { color: upColor, borderColor: upColor },
        label: { show: true, formatter: '{b}', position: 'bottom', color: upColor, fontSize: 10 },
      })
    }

    if (sellSignals.length) {
      option.series.push({
        name: '卖出信号', type: 'scatter', xAxisIndex: 0, yAxisIndex: 0,
        data: sellSignals.map(s => {
          const idx = d.dates.indexOf(s.date)
          if (idx < 0) return null
          const high = d.candles[idx]?.[3] || 0
          return [idx, high * 1.03]
        }).filter(Boolean),
        symbolSize: 10, symbol: 'triangle',
        symbolRotate: 180,
        itemStyle: { color: downColor },
        label: { show: true, formatter: '{b}', position: 'top', color: downColor, fontSize: 10 },
      })
    }
  }

  chart.setOption(option, true)
}

watch(() => props.code, (newCode) => {
  displayName.value = props.name || newCode
  load()
})

onMounted(() => {
  displayName.value = props.name || props.code
  load()
})

onUnmounted(() => {
  chart?.dispose()
})

// resize
const onResize = () => chart?.resize()
onMounted(() => window.addEventListener('resize', onResize))
onUnmounted(() => window.removeEventListener('resize', onResize))
</script>
