import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export default {
  // 仪表盘
  getMarketSnapshot() { return api.get('/market/snapshot') },
  getWatchlistQuotes(codes) { return api.get('/market/quotes', { params: { codes: codes?.join(',') } }) },
  getLimitUpPool() { return api.get('/market/limit-up') },

  // 信号扫描
  scanWatchlist(codes, minScore) { return api.post('/scan/watchlist', { codes, min_score: minScore }) },
  scanMarket(params) { return api.post('/scan/market', params) },
  scanNews(codes) { return api.post('/scan/news', { codes }) },

  // 图表
  getKline(code, start) { return api.get('/chart/kline', { params: { code, start } }) },
  getSentimentChart() { return api.get('/chart/sentiment') },

  // 报告
  getMorningReport(codes) { return api.post('/report/morning', { codes }) },
  getClosingReport(codes) { return api.post('/report/closing', { codes }) },

  // 设置
  getStockBasic() { return api.get('/stock/basic') },
}
