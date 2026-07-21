<template>
  <div class="chart-card card">
    <div class="card-header"><span class="card-title">🔥 连板分布</span></div>
    <div ref="chartDom" style="width:100%;height:280px"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({ boardDist: Object })
const chartDom = ref(null)
let chart = null

const render = () => {
  if (!chartDom.value || !props.boardDist) return
  if (!chart) chart = echarts.init(chartDom.value, 'dark')

  const dist = props.boardDist
  const boards = Object.keys(dist).map(Number).sort((a, b) => a - b)
  const counts = boards.map(b => dist[b])

  chart.setOption({
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#1a1a24', borderColor: '#333' },
    xAxis: { type: 'category', data: boards.map(b => `${b}板`), axisLabel: { color: '#888' }, axisLine: { lineStyle: { color: '#333' } } },
    yAxis: { type: 'value', axisLabel: { color: '#888' }, splitLine: { lineStyle: { color: '#1a1a24' } } },
    series: [{
      type: 'bar', data: counts,
      itemStyle: {
        borderRadius: [6, 6, 0, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#f0d078' },
          { offset: 1, color: '#a07828' },
        ]),
      },
      barWidth: '60%',
      label: { show: true, position: 'top', color: '#f0d078', fontWeight: 'bold' },
    }],
    grid: { left: '10%', right: '5%', top: '10%', bottom: '10%' },
  }, true)
}

watch(() => props.boardDist, render)
onMounted(render)
onUnmounted(() => chart?.dispose())
</script>
