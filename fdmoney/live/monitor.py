"""实盘监控 —— 实时行情监控 + 信号推送"""

from typing import Callable
from loguru import logger

from fdmoney.data.free_sources import tencent_quote, limit_up_sentiment


class LiveMonitor:
    """实时行情监控器"""

    def __init__(self, watchlist: list[str]):
        self.watchlist = watchlist
        self._callbacks: list[Callable] = []

    def on_signal(self, callback: Callable):
        """注册信号回调"""
        self._callbacks.append(callback)

    def tick(self) -> dict:
        """拉取一次行情"""
        quotes = tencent_quote(self.watchlist)
        return quotes

    def check_alerts(self, quotes: dict) -> list[str]:
        """检查告警条件 (涨跌停、异常放量等)"""
        alerts = []
        for code, q in quotes.items():
            if q.get("change_pct") and abs(q["change_pct"]) >= 9.5:
                alerts.append(f"⚠ {code} 涨跌幅 {q['change_pct']:+.2f}% 接近涨跌停")
        return alerts


def market_snapshot() -> dict:
    """市场快照——涨停情绪 + 热门股"""
    sentiment = limit_up_sentiment()
    logger.info(f"涨停: {sentiment['zt_count']}  炸板率: {sentiment['fail_rate']:.1%}")
    return sentiment
