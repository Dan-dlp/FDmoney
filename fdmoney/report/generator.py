"""早盘 & 收盘报告生成器。

借鉴 TradingAgents-CN 的多分析师协作思路，但精简为单页报告：
- 早盘: 今日关注信号 + 操作建议
- 收盘: 板块表现 + 收益分析 + 次日关注
"""

from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional

import pandas as pd
from loguru import logger

from fdmoney.scanner.engine import MarketScanner, StockCandidate
from fdmoney.data.free_sources import (
    limit_up_sentiment,
    limit_up_pool,
    tencent_quote,
)


@dataclass
class MorningReport:
    """早盘报告"""

    date: str = field(default_factory=lambda: date.today().isoformat())
    market_sentiment: dict = field(default_factory=dict)
    watchlist_signals: list[StockCandidate] = field(default_factory=list)
    market_top_signals: list[StockCandidate] = field(default_factory=list)
    news_alerts: list[dict] = field(default_factory=list)
    action_plan: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        """生成精简 Markdown 报告"""
        lines = [f"# 🌅 FDmoney 早盘报告 — {self.date}", ""]

        # ── 市场情绪 ──
        ms = self.market_sentiment
        lines.append("## 📊 市场情绪")
        lines.append(f"- 涨停: **{ms.get('zt_count', '?')}** 只  "
                     f"炸板率: **{ms.get('fail_rate', 0):.0%}**  "
                     f"最高连板: **{ms.get('max_board', '?')}** 板")
        lines.append(f"- 昨涨停晋级率: **{ms.get('promotion_rate', 0):.0%}**")
        lines.append("")

        # ── 自选股信号 ──
        lines.append("## ⭐ 自选股信号")
        if self.watchlist_signals:
            lines.append("| 代码 | 名称 | 价格 | 涨跌 | 信号 | 评分 |")
            lines.append("|------|------|------|------|------|------|")
            for c in self.watchlist_signals[:15]:
                lines.append(
                    f"| {c.symbol} | {c.name} | {c.close:.2f} | {c.pct_chg:+.1f}% "
                    f"| {c.signals.summary()} | {c.signals.buy_score} |"
                )
        else:
            lines.append("> 暂无信号")
        lines.append("")

        # ── 全市场 TOP 信号 ──
        lines.append("## 🔥 全市场买入信号 TOP 15")
        if self.market_top_signals:
            lines.append("| 代码 | 名称 | 价格 | 涨跌 | 信号 | 评分 | 行业 |")
            lines.append("|------|------|------|------|------|------|------|")
            for c in self.market_top_signals[:15]:
                lines.append(
                    f"| {c.symbol} | {c.name} | {c.close:.2f} | {c.pct_chg:+.1f}% "
                    f"| {c.signals.summary()} | {c.signals.buy_score} | {c.industry} |"
                )
        lines.append("")

        # ── 新闻催化 ──
        lines.append("## 📰 新闻催化")
        if self.news_alerts:
            for n in self.news_alerts[:5]:
                lines.append(f"- [{n['time']}] **{n['name']}**({n['code']}): {n['title']}")
        else:
            lines.append("> 暂无相关新闻")
        lines.append("")

        # ── 操作建议 ──
        lines.append("## 🎯 今日操作建议")
        for plan in self.action_plan:
            lines.append(f"- {plan}")
        if not self.action_plan:
            lines.append("- 观望为主，等待明确信号")

        return "\n".join(lines)


@dataclass
class ClosingReport:
    """收盘报告"""

    date: str = field(default_factory=lambda: date.today().isoformat())
    market_snapshot: dict = field(default_factory=dict)
    sector_performance: list[dict] = field(default_factory=list)
    watchlist_pnl: list[dict] = field(default_factory=list)
    next_day_focus: list[dict] = field(default_factory=list)
    strategy_notes: list[str] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [f"# 🌇 FDmoney 收盘报告 — {self.date}", ""]

        # ── 市场概况 ──
        ms = self.market_snapshot
        lines.append("## 📊 市场概况")
        lines.append(f"- 涨停: **{ms.get('zt_count', '?')}**  "
                     f"炸板率: **{ms.get('fail_rate', 0):.0%}**  "
                     f"最高连板: **{ms.get('max_board', '?')}** 板")
        lines.append("")

        # ── 板块表现 ──
        lines.append("## 🏭 板块表现")
        if self.sector_performance:
            lines.append("| 板块 | 涨跌 | 涨停数 |")
            lines.append("|------|------|--------|")
            for s in self.sector_performance[:10]:
                lines.append(f"| {s.get('name', '?')} | {s.get('pct', 0):+.1f}% | {s.get('zt', 0)} |")
        lines.append("")

        # ── 收益分析 ──
        lines.append("## 💰 今日收益分析")
        if self.watchlist_pnl:
            total_pnl = sum(w.get("pnl", 0) for w in self.watchlist_pnl)
            lines.append(f"- 自选股总收益: **{total_pnl:+.2f}%**")
            lines.append("| 代码 | 名称 | 今日涨跌 |")
            lines.append("|------|------|----------|")
            for w in self.watchlist_pnl[:15]:
                lines.append(f"| {w['code']} | {w['name']} | {w.get('pnl', 0):+.2f}% |")
        lines.append("")

        # ── 次日关注 ──
        lines.append("## 👀 次日关注")
        if self.next_day_focus:
            lines.append("| 代码 | 名称 | 关注理由 |")
            lines.append("|------|------|----------|")
            for f in self.next_day_focus[:10]:
                lines.append(f"| {f['code']} | {f['name']} | {f['reason']} |")
        lines.append("")

        # ── 策略改进 ──
        lines.append("## 🔧 策略笔记")
        for note in self.strategy_notes:
            lines.append(f"- {note}")
        if not self.strategy_notes:
            lines.append("- 无特别记录")

        return "\n".join(lines)


class ReportGenerator:
    """报告生成器"""

    def __init__(self, scanner: MarketScanner):
        self.scanner = scanner

    def morning_report(self) -> MorningReport:
        """生成早盘报告"""
        logger.info("生成早盘报告...")

        # 市场情绪
        sentiment = limit_up_sentiment()

        # 自选股扫描
        watchlist = self.scanner.scan_watchlist()

        # 全市场 TOP 信号 (早盘用昨收数据，轻量扫描)
        # 为避免全量扫描太慢，仅扫描自选股+涨停池涉及的股票
        zt_pool = limit_up_pool()
        zt_codes = [s.get("c", "") for s in zt_pool[:30]]
        # 合并自选股和涨停股去重
        all_scan = set(self.scanner.watchlist)
        for c in zt_codes:
            if c and len(c) == 6:
                all_scan.add(c)

        candidates = []
        for sym in list(all_scan)[:50]:  # 限制50只防止太慢
            ts_code = f"{sym}.{'SH' if sym.startswith('6') else 'SZ'}"
            c = self.scanner._analyze_single(ts_code)
            if c:
                candidates.append(c)

        candidates.sort(key=lambda x: x.rank_key(), reverse=True)

        # 新闻催化
        news = self.scanner.scan_news_catalysts()

        # 操作建议
        action_plan = self._gen_action_plan(candidates, sentiment)

        return MorningReport(
            market_sentiment=sentiment,
            watchlist_signals=watchlist,
            market_top_signals=candidates[:15],
            news_alerts=news,
            action_plan=action_plan,
        )

    def closing_report(self) -> ClosingReport:
        """生成收盘报告"""
        logger.info("生成收盘报告...")

        sentiment = limit_up_sentiment()

        # 板块表现
        sectors = self._get_sector_performance()

        # 自选股收益
        pnl = self._get_watchlist_pnl()

        # 次日关注
        next_day = self._gen_next_day_focus()

        # 策略笔记
        notes = self._gen_strategy_notes(sentiment)

        return ClosingReport(
            market_snapshot=sentiment,
            sector_performance=sectors,
            watchlist_pnl=pnl,
            next_day_focus=next_day,
            strategy_notes=notes,
        )

    def _gen_action_plan(
        self, candidates: list[StockCandidate], sentiment: dict
    ) -> list[str]:
        """生成操作建议"""
        plans = []

        # 市场情绪判断
        fail_rate = sentiment.get("fail_rate", 0)
        if fail_rate > 0.4:
            plans.append(f"⚠️ 炸板率偏高({fail_rate:.0%})，追高风险大，建议低吸")
        elif fail_rate < 0.2:
            plans.append(f"✅ 炸板率低({fail_rate:.0%})，短线情绪好，可适度参与")

        # 信号强度
        strong = [c for c in candidates if c.signals.strong_buy]
        if strong:
            plans.append(f"🔥 强买信号 {len(strong)} 只: "
                         + ", ".join(f"{c.symbol} {c.name}" for c in strong[:5]))

        cross = [c for c in candidates if c.signals.macd_golden_cross]
        if cross:
            plans.append(f"📈 MACD金叉 {len(cross)} 只: "
                         + ", ".join(f"{c.symbol}" for c in cross[:5]))

        oversold = [c for c in candidates if c.signals.rsi_oversold]
        if oversold:
            plans.append(f"📉 RSI超卖 {len(oversold)} 只(可关注反弹): "
                         + ", ".join(f"{c.symbol}" for c in oversold[:5]))

        return plans[:6]  # 最多6条

    def _get_sector_performance(self) -> list[dict]:
        """获取板块涨跌排名"""
        from fdmoney.data.free_sources import em_get

        url = "https://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": 1, "pz": 20, "po": 1,
            "np": 1, "fltt": 2, "invt": 2,
            "fid": "f3",
            "fs": "m:90+t:2",  # 行业板块
            "fields": "f2,f3,f4,f12,f14",
        }
        data = em_get(url, params)
        items = data.get("data", {}).get("diff", []) if isinstance(data, dict) else []
        return [
            {
                "name": it.get("f14", "?"),
                "code": it.get("f12", ""),
                "pct": it.get("f3", 0),
                "zt": it.get("f104", 0) if "f104" in it else 0,
            }
            for it in items[:15]
        ]

    def _get_watchlist_pnl(self) -> list[dict]:
        """获取自选股今日收益"""
        if not self.scanner.watchlist:
            return []

        quotes = tencent_quote(self.scanner.watchlist)
        result = []
        for code, q in quotes.items():
            result.append({
                "code": code,
                "name": q.get("name", "?"),
                "pnl": q.get("change_pct", 0),
            })
        return sorted(result, key=lambda x: x["pnl"], reverse=True)

    def _gen_next_day_focus(self) -> list[dict]:
        """生成次日关注"""
        # 扫描自选股，找出信号最强的
        watchlist = self.scanner.scan_watchlist()
        result = []
        for c in sorted(watchlist, key=lambda x: x.rank_key(), reverse=True)[:10]:
            reason = c.signals.summary()
            if reason != "—":
                result.append({
                    "code": c.symbol,
                    "name": c.name,
                    "reason": reason,
                })
        return result[:10]

    def _gen_strategy_notes(self, sentiment: dict) -> list[str]:
        """策略改进笔记"""
        notes = []
        fail_rate = sentiment.get("fail_rate", 0)
        if fail_rate > 0.3:
            notes.append(f"炸板率 {fail_rate:.0%} 偏高，考虑收紧追涨策略")
        if sentiment.get("zt_count", 0) > 80:
            notes.append("涨停数多，市场情绪亢奋，注意风险")
        return notes
