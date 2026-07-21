"""全市场扫描器 + 自选股监控。

扫描逻辑:
1. 遍历全市场股票，计算技术指标
2. 检测买入信号(金叉/超卖/放量突破/多头排列等)
3. 结合新闻面(东财新闻+财联社电报)和涨停潜力
4. 按信号强度排序，输出 TOP 候选
"""

from dataclasses import dataclass, field
from typing import Optional

import pandas as pd
from loguru import logger

from fdmoney.data.tushare_client import tushare
from fdmoney.analysis.indicators import calc_all_indicators, detect_signals, Signals


@dataclass
class StockCandidate:
    """扫描候选股票"""

    ts_code: str           # 000001.SZ
    symbol: str            # 000001
    name: str
    signals: Signals
    close: float
    pct_chg: float
    pe_ttm: Optional[float] = None
    total_mv: Optional[float] = None  # 总市值(亿)
    industry: str = ""

    def rank_key(self) -> float:
        """排序键：信号强度 + 涨跌幅 + 成交量"""
        s = self.signals
        return s.buy_score * 10 + abs(s.change_pct) * 2 + s.vol_ratio_val

    def brief(self) -> str:
        return (f"{self.symbol} {self.name:6s} "
                f"¥{self.close:.2f} {self.pct_chg:+.1f}% "
                f"score:{self.signals.buy_score} "
                f"[{self.signals.summary()}]")


class MarketScanner:
    """全市场扫描器"""

    def __init__(self, watchlist: list[str] | None = None):
        """
        Args:
            watchlist: 自选股列表，如 ['600519', '000001']
        """
        self.watchlist = watchlist or []
        # 缓存股票基础信息
        self._stock_info: pd.DataFrame | None = None

    def _ensure_stock_info(self):
        """加载全市场股票基本信息"""
        if self._stock_info is None:
            df = tushare.stock_basic(list_status="L")
            if df is not None:
                self._stock_info = df
                logger.info(f"加载 {len(df)} 只上市股票")

    def scan_watchlist(self, trade_date: str | None = None) -> list[StockCandidate]:
        """扫描自选股"""
        self._ensure_stock_info()
        candidates = []
        for symbol in self.watchlist:
            ts_code = f"{symbol}.{'SH' if symbol.startswith('6') else 'SZ'}"
            c = self._analyze_single(ts_code, trade_date)
            if c:
                candidates.append(c)
        candidates.sort(key=lambda x: x.rank_key(), reverse=True)
        return candidates

    def scan_market(
        self,
        trade_date: str | None = None,
        top_n: int = 30,
        min_buy_score: int = 3,
        # 可选过滤
        industry: str | None = None,
        min_mv: float | None = None,           # 最小市值(亿)
        max_mv: float | None = None,           # 最大市值(亿)
    ) -> list[StockCandidate]:
        """全市场扫描，返回买入信号的 TOP N 股票。

        从全市场选出 buy_score >= min_buy_score 的股票，
        按综合评分排序返回 top_n。

        注意: 全量扫描耗时较长(需逐个拉取日线)，建议先用 filter 缩小范围。
        """
        self._ensure_stock_info()
        if self._stock_info is None:
            return []

        info = self._stock_info.copy()

        # 行业过滤
        if industry:
            info = info[info["industry"].str.contains(industry, na=False)]

        candidates = []
        total = len(info)
        for i, row in info.iterrows():
            ts_code = row["ts_code"]
            if (i + 1) % 100 == 0:
                logger.debug(f"扫描进度: {i+1}/{total}")

            c = self._analyze_single(ts_code, trade_date)
            if c and c.signals.buy_score >= min_buy_score:
                # 市值过滤
                if min_mv and c.total_mv and c.total_mv < min_mv:
                    continue
                if max_mv and c.total_mv and c.total_mv > max_mv:
                    continue
                candidates.append(c)

                # 提前截断优化: 如果已经收集了足够多的高分候选
                if len(candidates) >= top_n * 3:
                    break

        # 按综合评分排序
        candidates.sort(key=lambda x: x.rank_key(), reverse=True)
        return candidates[:top_n]

    def scan_limit_up_watch(self) -> list[dict]:
        """扫描可能涨停的股票 - 基于涨停池 + 昨涨停持续"""
        from fdmoney.data.free_sources import limit_up_pool, limit_up_sentiment as _sent

        pool = limit_up_pool()
        sentiment = _sent()

        result = []
        for s in pool[:20]:
            result.append({
                "name": s.get("n", "?"),
                "code": s.get("c", "?"),
                "pct": s.get("p", 0),
                "boards": s.get("lbc", 0),  # 连板数
                "reason": s.get("hybk", ""),  # 所属概念
                "fd_amount": s.get("fbt", 0),  # 封单额
            })

        return result

    def scan_news_catalysts(self, watchlist: list[str] | None = None) -> list[dict]:
        """扫描新闻催化: 全市场电报中有提及的股票"""
        from fdmoney.data.free_sources import em_get

        targets = set(watchlist or self.watchlist)
        url = "https://np-weblist.eastmoney.com/comm/api/getNewsRows"
        data = em_get(url, {"client": "pc", "limit": 50, "pageIndex": 1})

        news_items = data.get("data", {}).get("rows", []) if isinstance(data, dict) else []
        result = []
        for item in news_items:
            title = item.get("title", "")
            # 检查标题是否提到自选股
            for sym in targets:
                name = self._get_name(sym)
                if sym in title or name in title:
                    result.append({
                        "code": sym,
                        "name": name,
                        "title": title,
                        "time": item.get("showTime", ""),
                    })
        return result

    def _analyze_single(
        self, ts_code: str, trade_date: str | None = None
    ) -> Optional[StockCandidate]:
        """分析单只股票"""
        try:
            df = tushare.daily(ts_code=ts_code, start_date="20240101", end_date=trade_date)
            if df is None or len(df) < 60:
                return None

            df = df.sort_values("trade_date")
            df["pct_chg"] = df["close"].pct_change() * 100
            df = calc_all_indicators(df)
            sig = detect_signals(df)

            # 基本信息
            symbol = ts_code.split(".")[0]
            last = df.iloc[-1]
            name = self._get_name(symbol)
            info_row = self._get_info_row(ts_code)

            return StockCandidate(
                ts_code=ts_code,
                symbol=symbol,
                name=name,
                signals=sig,
                close=float(last["close"]),
                pct_chg=float(sig.change_pct),
                pe_ttm=float(last.get("pe_ttm", 0)) if last.get("pe_ttm") else None,
                total_mv=(
                    float(info_row.get("total_mv", 0)) / 1e8
                    if info_row is not None and info_row.get("total_mv")
                    else None
                ),
                industry=(
                    str(info_row.get("industry", ""))
                    if info_row is not None else ""
                ),
            )
        except Exception as e:
            logger.debug(f"扫描 {ts_code} 失败: {e}")
            return None

    def _get_name(self, symbol: str) -> str:
        if self._stock_info is not None:
            match = self._stock_info[self._stock_info["symbol"] == symbol]
            if not match.empty:
                return str(match.iloc[0]["name"])
        return symbol

    def _get_info_row(self, ts_code: str) -> Optional[pd.Series]:
        if self._stock_info is not None:
            match = self._stock_info[self._stock_info["ts_code"] == ts_code]
            if not match.empty:
                return match.iloc[0]
        return None
