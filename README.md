# FDmoney

> 个性化量化交易系统 — 双数据源架构 · 策略引擎 · 回测 · 风控

## 架构

```
FDmoney
│
├── 数据层 (data/)
│   ├── Tushare  →  复权日线 / 财务三表 / 分钟线 / 因子 / 指数成分
│   └── 免费源   →  实时行情 / 资金流 / 龙虎榜 / 涨停板 / 舆情
│                   借鉴 a-stock-data (7.5k⭐) 10层免费数据源架构
│
├── 策略层 (strategy/)
│   策略基类 + 信号生成 + 因子计算
│
├── 回测层 (backtest/)
│   事件驱动回测引擎
│
├── 风控层 (risk/)
│   仓位管理 / 止损止盈 / 最大回撤控制
│
└── 实盘层 (live/)
│   实时监控 / 信号推送
```

## 数据源

| 数据层 | 来源 | 用途 |
|--------|------|------|
| **核心量化** | Tushare | 复权日线、财务数据、分钟线、指数权重 |
| **实时感知** | 免费源（东财/腾讯/通达信/新浪） | 行情、资金流、龙虎榜、涨停板、舆情 |

## 快速开始

```bash
pip install -e ".[dev]"
cp config/.env.example config/.env   # 填入 Tushare token
python scripts/fetch_data.py         # 拉取数据
```

## 项目结构

```
FDmoney/
├── fdmoney/           # 核心包
│   ├── data/          # 数据层
│   ├── strategy/      # 策略引擎
│   ├── backtest/      # 回测系统
│   ├── risk/          # 风控
│   └── live/          # 实盘监控
├── scripts/           # 命令行工具
├── notebooks/         # Jupyter 研究笔记
├── config/            # 配置文件
└── tests/             # 测试
```

## 借鉴项目

- [a-stock-data](https://github.com/simonlin1212/a-stock-data) — A股全栈数据工具包 (7.5k⭐)
- [Tushare](https://tushare.pro) — 量化数据平台

## 许可证

MIT
