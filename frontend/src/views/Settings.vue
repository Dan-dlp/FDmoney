<template>
  <div class="settings">
    <div class="card">
      <div class="card-header"><span class="card-title">⚙️ 设置</span></div>

      <div class="settings-section">
        <h3>⭐ 自选股管理</h3>
        <div class="input-row" style="margin-bottom:12px">
          <input
            class="input"
            v-model="newStock"
            placeholder="输入6位股票代码，如 600519"
            @keyup.enter="addStock"
            maxlength="6"
          />
          <button class="btn btn-primary" @click="addStock">添加</button>
        </div>
        <div class="watchlist-tags" v-if="watchlist.length > 0">
          <div v-for="(s, i) in watchlist" :key="s" class="watchlist-tag">
            {{ s }}
            <span class="remove" @click="removeStock(i)">✕</span>
          </div>
        </div>
        <p v-else style="color:var(--text-muted);font-size:0.85rem">暂无自选股，请添加</p>
      </div>

      <div class="settings-section">
        <h3>🔍 扫描参数</h3>
        <div style="display:flex;gap:16px;align-items:center">
          <label style="color:var(--text-secondary);font-size:0.85rem">最低买入评分:</label>
          <input class="input" type="number" v-model.number="minScore" min="1" max="10" style="width:80px" />
          <label style="color:var(--text-secondary);font-size:0.85rem">返回结果数:</label>
          <input class="input" type="number" v-model.number="topN" min="5" max="50" style="width:80px" />
        </div>
      </div>

      <button class="btn btn-primary" @click="saveSettings">💾 保存设置</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const watchlist = ref(['600519', '000001', '300750', '000858', '601318'])
const newStock = ref('')
const minScore = ref(3)
const topN = ref(15)

const addStock = () => {
  const code = newStock.value.trim()
  if (code.length === 6 && /^\d{6}$/.test(code) && !watchlist.value.includes(code)) {
    watchlist.value.push(code)
    newStock.value = ''
  }
}

const removeStock = (i) => { watchlist.value.splice(i, 1) }

const saveSettings = () => {
  alert('设置已保存')
}
</script>
