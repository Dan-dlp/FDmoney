# FDmoney

> 个性化量化交易系统 v0.2.0
>
> 双数据源 · 技术分析 · 全市场扫描 · 早盘/收盘报告 · Streamlit 仪表盘

## 架构

```
FDmoney
│
├── 📊 数据层 (data/)
│   ├── Tushare   → 复权日线 / 财务三表 / 分钟线 / 指数成分
│   └── 免费源   → 腾讯行情 / 通达信K线 / 东财涨停板 / 龙虎榜 / 资金流
│                   借鉴 a-stock-data (7.5k⭐)
│
├── 📈 分析层 (analysis/)
│   MACD 金叉死叉 · RSI 超买超卖 · KDJ · 布林带 · 均线排列 · 量价突破
│   信号评分系统 (0-10) + 多信号共振检测
│   借鉴 TradingAgents-CN 技术分析设计
│
├── 🔍 扫描层 (scanner/)
│   自选股监控 · 全市场买入信号扫描 · 新闻催化匹配 · 涨停潜力识别
│
├── 📋 报告层 (report/)
│   早盘报告 → 市场情绪 + 信号扫描 + 新闻催化 + 操作建议
│   收盘报告 → 板块表现 + 收益分析 + 次日关注 + 策略改进
│
├── 📉 策略层 (strategy/)
│   双均线 / 趋势跟随 / 均值回归 → 可扩展
│
├── ⏮ 回测层 (backtest/)
│   事件驱动回测 · 手续费/滑点 · 基准对比 · Sharpe/回撤
│
├── 🛡 风控层 (risk/)
│   仓位管理 · 止损止盈 · 回撤熔断
│
└── 🖥 前端 (frontend/)
    Streamlit 仪表盘 → 实时行情 · 信号扫描 · 报告查看
```

## 快速开始

```bash
# 1. 安装
cd "/Users/dan/Desktop/项目/找钱"
pip install -e ".[dev]"

# 2. 配置 Tushare token
cp config/.env.example config/.env
# 编辑 config/.env 填入你的 token

# 3. 启动仪表盘
streamlit run frontend/app.py

# 4. CLI 工具
python scripts/fetch_data.py daily 000001.SZ      # 拉取日线
python scripts/fetch_data.py quote 600519,000001  # 实时行情
python scripts/fetch_data.py zt                   # 涨停情绪
```

## 前端页面

| 页面 | 功能 |
|------|------|
| 📊 仪表盘 | 市场快照 + 自选股实时行情 + 涨停池 |
| 🔍 信号扫描 | 自选股/全市场 技术信号检测（金叉/超卖/放量） |
| 🌅 早盘报告 | 开盘前：市场情绪 + TOP信号 + 新闻催化 + 操作建议 |
| 🌇 收盘报告 | 收盘后：板块表现 + 收益分析 + 次日关注 + 策略笔记 |

## 借鉴项目

- [a-stock-data](https://github.com/simonlin1212/a-stock-data) — A股全栈数据工具包 (7.5k⭐)
- [TradingAgents-CN](https://github.com/hsliuping/TradingAgents-CN) — 多Agent协作框架
- [Tushare](https://tushare.pro) — 量化数据平台

## 项目结构

```
FDmoney/
├── fdmoney/           # 核心包
│   ├── data/          # 数据层: Tushare + 免费源
│   ├── analysis/      # 技术分析: MACD/RSI/KDJ/布林 ★v0.2
│   ├── scanner/       # 全市场扫描器 ★v0.2
│   ├── report/        # 早盘/收盘报告 ★v0.2
│   ├── strategy/      # 策略引擎
│   ├── backtest/      # 回测系统
│   ├── risk/          # 风控
│   └── live/          # 实盘监控
├── frontend/          # Streamlit 前端 ★v0.2
├── scripts/           # CLI 工具
├── config/            # 配置文件
└── tests/             # 测试
```

## 许可证

MIT
