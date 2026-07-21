"""FDmoney FastAPI 后端 — 为 Vue 前端提供数据 API"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from fdmoney.data.free_sources import (
    tencent_quote, limit_up_sentiment, limit_up_pool, em_get,
)
from fdmoney.scanner.engine import MarketScanner
from fdmoney.report.generator import ReportGenerator
from fdmoney.data.tushare_client import tushare

from fdmoney.analysis.indicators import calc_all_indicators, detect_signals

app = FastAPI(title="FDmoney API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ═══════════════════════════════════════════
# 全局状态
# ═══════════════════════════════════════════
WATCHLIST = ["600519", "000001", "300750", "000858", "601318"]
scanner = MarketScanner(WATCHLIST)
generator = ReportGenerator(scanner)


# ═══════════════════════════════════════════
# 市场数据 API
# ═══════════════════════════════════════════

@app.get("/api/market/snapshot")
def market_snapshot():
    """市场情绪快照"""
    return limit_up_sentiment()


@app.get("/api/market/quotes")
def market_quotes(codes: str = ""):
    """实时行情。codes: 逗号分隔的股票代码"""
    if not codes:
        codes = ",".join(WATCHLIST)
    code_list = [c.strip() for c in codes.split(",") if c.strip()]
    quotes = tencent_quote(code_list)
    result = []
    for code, q in quotes.items():
        result.append({
            "code": code,
            "name": q.get("name", ""),
            "price": q.get("price"),
            "change_pct": q.get("change_pct"),
            "pe_ttm": q.get("pe_ttm"),
            "pb": q.get("pb"),
            "total_mv": q.get("total_mv"),
            "circ_mv": q.get("circ_mv"),
            "turnover_rate": q.get("turnover_rate"),
            "high": q.get("high"),
            "low": q.get("low"),
            "volume": q.get("volume"),
            "amount": q.get("amount"),
            "high_limit": q.get("high_limit"),
            "low_limit": q.get("low_limit"),
        })
    return result


@app.get("/api/market/limit-up")
def market_limit_up():
    """涨停池"""
    try:
        pool = limit_up_pool()
        # 安全序列化：确保所有值都是 JSON 兼容的
        result = []
        for s in (pool or [])[:30]:
            if not isinstance(s, dict):
                continue
            result.append({
                "n": str(s.get("n", "")),
                "c": str(s.get("c", "")),
                "p": float(s.get("p", 0) or 0),
                "lbc": int(s.get("lbc", 0) or 0),
                "fbt": float(s.get("fbt", 0) or 0),
                "hybk": str(s.get("hybk", "")),
            })
        return result
    except Exception as e:
        return []


# ═══════════════════════════════════════════
# 扫描 API
# ═══════════════════════════════════════════

class ScanRequest(BaseModel):
    codes: list[str] = []
    min_score: int = 3


@app.post("/api/scan/watchlist")
def scan_watchlist(req: ScanRequest):
    """扫描自选股信号"""
    if req.codes:
        scanner.watchlist = req.codes
    candidates = scanner.scan_watchlist()
    result = []
    for c in candidates:
        if c.signals.buy_score < req.min_score:
            continue
        result.append({
            "symbol": c.symbol,
            "name": c.name,
            "close": c.close,
            "pct_chg": c.pct_chg,
            "buy_score": c.signals.buy_score,
            "signals": {
                "summary": c.signals.summary(),
                "ma_golden_cross": c.signals.ma_golden_cross,
                "macd_golden_cross": c.signals.macd_golden_cross,
                "kdj_golden_cross": c.signals.kdj_golden_cross,
                "rsi_oversold": c.signals.rsi_oversold,
                "volume_breakout": c.signals.volume_breakout,
                "ma_bullish": c.signals.ma_bullish,
                "strong_buy": c.signals.strong_buy,
                "buy_score": c.signals.buy_score,
            },
            "industry": c.industry,
            "pe_ttm": c.pe_ttm,
            "total_mv": c.total_mv,
        })
    return result


@app.post("/api/scan/news")
def scan_news(req: ScanRequest):
    """扫描新闻催化"""
    if req.codes:
        scanner.watchlist = req.codes
    return scanner.scan_news_catalysts()


# ═══════════════════════════════════════════
# 报告 API
# ═══════════════════════════════════════════

class ReportRequest(BaseModel):
    codes: list[str] = []


@app.post("/api/report/morning")
def morning_report(req: ReportRequest):
    """生成早盘报告"""
    if req.codes:
        scanner.watchlist = req.codes
    report = generator.morning_report()

    # 序列化为 JSON
    return {
        "date": report.date,
        "market_sentiment": report.market_sentiment,
        "watchlist_signals": [
            {
                "symbol": c.symbol,
                "name": c.name,
                "close": c.close,
                "pct_chg": c.pct_chg,
                "buy_score": c.signals.buy_score,
                "signals": {"summary": c.signals.summary()},
            }
            for c in report.watchlist_signals
        ],
        "market_top_signals": [
            {
                "symbol": c.symbol,
                "name": c.name,
                "close": c.close,
                "pct_chg": c.pct_chg,
                "buy_score": c.signals.buy_score,
                "signals": {"summary": c.signals.summary()},
                "industry": c.industry,
            }
            for c in report.market_top_signals[:15]
        ],
        "news_alerts": report.news_alerts,
        "action_plan": report.action_plan,
    }


@app.post("/api/report/closing")
def closing_report(req: ReportRequest):
    """生成收盘报告"""
    if req.codes:
        scanner.watchlist = req.codes
    report = generator.closing_report()

    return {
        "date": report.date,
        "market_snapshot": report.market_snapshot,
        "sector_performance": report.sector_performance,
        "watchlist_pnl": report.watchlist_pnl,
        "next_day_focus": report.next_day_focus,
        "strategy_notes": report.strategy_notes,
    }


# ═══════════════════════════════════════════
# 股票基础信息 API
# ═══════════════════════════════════════════

@app.get("/api/stock/basic")
def stock_basic():
    """全市场股票列表"""
    df = tushare.stock_basic(list_status="L")
    if df is not None:
        return df[["ts_code", "symbol", "name", "industry", "area"]].to_dict("records")
    return []


# ═══════════════════════════════════════════
# 图表数据 API
# ═══════════════════════════════════════════

@app.get("/api/chart/kline")
def chart_kline(code: str = "600519", start: str = "20250101", end: str = ""):
    """K线数据 + 技术指标 + 信号。前端 ECharts 直接用。"""
    ts_code = f"{code}.{'SH' if code.startswith('6') else 'SZ'}"
    df = tushare.daily(ts_code=ts_code, start_date=start)
    if df is None or len(df) < 2:
        return {"candles": [], "signals": [], "ma": {}}

    df = df.sort_values("trade_date")
    df = calc_all_indicators(df)

    # 检测所有历史信号
    signals = []
    for i in range(30, len(df)):
        sub = df.iloc[: i + 1]
        sig = detect_signals(sub)
        date_str = str(sub.iloc[-1]["trade_date"])
        if sig.macd_golden_cross:
            signals.append({"date": date_str, "type": "macd_golden", "label": "MACD金叉"})
        if sig.macd_death_cross:
            signals.append({"date": date_str, "type": "macd_death", "label": "MACD死叉"})
        if sig.ma_golden_cross:
            signals.append({"date": date_str, "type": "ma_golden", "label": "MA金叉"})
        if sig.strong_buy:
            signals.append({"date": date_str, "type": "strong_buy", "label": "🔥强买"})

    # candles: [open, close, low, high] 格式
    candles = []
    ma5, ma10, ma20, ma60 = [], [], [], []
    dates = []
    for _, row in df.iterrows():
        dates.append(str(row["trade_date"]))
        candles.append([
            float(row["open"]), float(row["close"]),
            float(row["low"]), float(row["high"]),
        ])
        ma5.append(float(row.get("ma5", 0) or 0))
        ma10.append(float(row.get("ma10", 0) or 0))
        ma20.append(float(row.get("ma20", 0) or 0))
        ma60.append(float(row.get("ma60", 0) or 0))

    return {
        "name": code,
        "dates": dates,
        "candles": candles,
        "signals": signals[-20:],  # 最近20个信号
        "ma": {"ma5": ma5, "ma10": ma10, "ma20": ma20, "ma60": ma60},
        "latest_rsi": float(df.iloc[-1].get("rsi14", 50)),
        "latest_macd": {
            "dif": float(df.iloc[-1].get("dif", 0)),
            "dea": float(df.iloc[-1].get("dea", 0)),
            "hist": float(df.iloc[-1].get("macd_hist", 0)),
        },
        "latest_kdj": {
            "k": float(df.iloc[-1].get("kdj_k", 50)),
            "d": float(df.iloc[-1].get("kdj_d", 50)),
            "j": float(df.iloc[-1].get("kdj_j", 50)),
        },
    }


@app.get("/api/chart/sentiment")
def chart_sentiment():
    """涨停情绪数据（兼容周末无数据返回默认值）"""
    try:
        from fdmoney.data.free_sources import limit_up_pool, em_get
        pool = limit_up_pool()
        # 按连板数统计
        board_stats = {}
        for s in (pool or []):
            b = int(s.get("c", 0) or 0)
            board_stats[b] = board_stats.get(b, 0) + 1
        return {"pool": pool[:30], "board_dist": board_stats}
    except:
        return {"pool": [], "board_dist": {}}


# ═══════════════════════════════════════════
# 启动
# ═══════════════════════════════════════════

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
