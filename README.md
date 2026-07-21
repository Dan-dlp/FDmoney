# FDmoney

> 个性化量化交易系统 v0.3.0
>
> Vue 3 黑金仪表盘 · 双数据源 · 全市场扫描 · 早盘/收盘报告

## 架构

```
FDmoney
├── 🖥  frontend/     Vue 3 + Vite 黑金仪表盘
│     Dashboard · 信号扫描 · 早盘报告 · 收盘报告
├── 🔌  backend/      FastAPI 数据服务
├── 📊  fdmoney/      核心引擎
│     ├── data/       Tushare + 免费源(东财/腾讯/通达信)
│     ├── analysis/   MACD/RSI/KDJ/布林 + 信号评分
│     ├── scanner/    全市场扫描 + 自选股监控
│     ├── report/     早盘/收盘报告生成
│     ├── strategy/   策略引擎
│     ├── backtest/   回测系统
│     └── risk/       风控
└── scripts/          CLI 工具
```

## 快速开始

```bash
# 一键启动
bash start.sh

# 或分别启动
python backend/server.py &          # 后端 :8000
cd frontend && npm run dev          # 前端 :5173
```

打开 http://localhost:5173

## 前端页面

黑金高级风 Vue 3 SPA，5 个 tab：

| 页面 | 功能 |
|------|------|
| 📊 仪表盘 | 市场快照 + 自选股实时行情 + 涨停池 |
| 🔍 信号扫描 | 自选股/全市场 技术信号检测（金叉/超卖/放量） |
| 🌅 早盘报告 | 开盘前：市场情绪 + TOP信号 + 新闻催化 + 操作建议 |
| 🌇 收盘报告 | 收盘后：板块表现 + 收益分析 + 次日关注 |
| ⚙️ 设置 | 自选股管理 + 扫描参数 |

## 借鉴项目

- [a-stock-data](https://github.com/simonlin1212/a-stock-data) — A股全栈数据工具包 (7.5k⭐)
- [TradingAgents-CN](https://github.com/hsliuping/TradingAgents-CN) — 多Agent协作框架
- [Tushare](https://tushare.pro) — 量化数据平台

## 许可证

MIT
