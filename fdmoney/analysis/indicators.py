"""技术指标计算与信号检测引擎。

借鉴 TradingAgents-CN 的指标设计，精简为核心实用集：
- MACD: 金叉/死叉/顶底背离
- RSI: 超买超卖
- KDJ: 金叉死叉
- 布林带: 突破上下轨
- 均线: 金叉死叉/多头排列/空头排列
- 量价: 放量突破/缩量回调
"""

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd


# ═══════════════════════════════════════════
# 基础指标计算
# ═══════════════════════════════════════════

def calc_ma(close: pd.Series, period: int) -> pd.Series:
    return close.rolling(period, min_periods=1).mean()


def calc_ema(close: pd.Series, period: int) -> pd.Series:
    return close.ewm(span=period, adjust=False).mean()


def calc_macd(close: pd.Series, fast=12, slow=26, signal=9) -> pd.DataFrame:
    dif = calc_ema(close, fast) - calc_ema(close, slow)
    dea = dif.ewm(span=signal, adjust=False).mean()
    hist = 2 * (dif - dea)  # 柱状图
    return pd.DataFrame({"dif": dif, "dea": dea, "macd_hist": hist})


def calc_rsi(close: pd.Series, period=14) -> pd.Series:
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def calc_kdj(high: pd.Series, low: pd.Series, close: pd.Series, n=9, m1=3, m2=3) -> pd.DataFrame:
    lowest_low = low.rolling(n).min()
    highest_high = high.rolling(n).max()
    rsv = (close - lowest_low) / (highest_high - lowest_low).replace(0, np.nan) * 100
    k = rsv.ewm(com=m1 - 1, adjust=False).mean()
    d = k.ewm(com=m2 - 1, adjust=False).mean()
    j = 3 * k - 2 * d
    return pd.DataFrame({"k": k, "d": d, "j": j})


def calc_boll(close: pd.Series, period=20, std=2.0) -> pd.DataFrame:
    ma = close.rolling(period).mean()
    std_val = close.rolling(period).std()
    upper = ma + std * std_val
    lower = ma - std * std_val
    return pd.DataFrame({"boll_mid": ma, "boll_upper": upper, "boll_lower": lower})


def calc_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """一次性计算所有技术指标并添加到 DataFrame"""
    df = df.copy()

    # 均线
    for p in [5, 10, 20, 60, 120]:
        df[f"ma{p}"] = calc_ma(df["close"], p)

    # MACD
    macd_df = calc_macd(df["close"])
    df["dif"] = macd_df["dif"]
    df["dea"] = macd_df["dea"]
    df["macd_hist"] = macd_df["macd_hist"]

    # RSI
    df["rsi14"] = calc_rsi(df["close"], 14)
    df["rsi6"] = calc_rsi(df["close"], 6)

    # KDJ
    kdj_df = calc_kdj(df["high"], df["low"], df["close"])
    df["kdj_k"] = kdj_df["k"]
    df["kdj_d"] = kdj_df["d"]
    df["kdj_j"] = kdj_df["j"]

    # 布林带
    boll_df = calc_boll(df["close"])
    df["boll_upper"] = boll_df["boll_upper"]
    df["boll_mid"] = boll_df["boll_mid"]
    df["boll_lower"] = boll_df["boll_lower"]

    # 成交量均线
    df["vol_ma5"] = df["volume"].rolling(5).mean()
    df["vol_ma20"] = df["volume"].rolling(20).mean()
    df["vol_ratio"] = df["volume"] / df["vol_ma5"].replace(0, np.nan)

    return df


# ═══════════════════════════════════════════
# 信号检测
# ═══════════════════════════════════════════

@dataclass
class Signals:
    """信号容器"""

    # 金叉/死叉
    ma_golden_cross: bool = False       # MA5上穿MA20
    ma_death_cross: bool = False        # MA5下穿MA20
    macd_golden_cross: bool = False     # DIF上穿DEA
    macd_death_cross: bool = False      # DIF下穿DEA
    kdj_golden_cross: bool = False      # K上穿D
    kdj_death_cross: bool = False       # K下穿D

    # 超买超卖
    rsi_oversold: bool = False          # RSI<30 超卖
    rsi_overbought: bool = False        # RSI>70 超买
    kdj_oversold: bool = False          # KDJ_J<0
    kdj_overbought: bool = False        # KDJ_J>100

    # 布林带
    boll_lower_touch: bool = False      # 触及下轨
    boll_upper_touch: bool = False      # 触及上轨

    # 均线排列
    ma_bullish: bool = False            # MA5>MA10>MA20 多头排列
    ma_bearish: bool = False            # MA5<MA10<MA20 空头排列

    # 量价
    volume_breakout: bool = False       # 放量(>2倍)上涨
    volume_shrink: bool = False         # 缩量(<0.5倍)回调

    # 综合
    strong_buy: bool = False            # 多个信号共振买入
    strong_sell: bool = False           # 多个信号共振卖出
    near_limit_up: bool = False         # 接近涨停(>8%)

    # 评分
    buy_score: int = 0                  # 买入信号强度 0-10
    sell_score: int = 0                 # 卖出信号强度 0-10

    # 数值
    rsi_val: float = 50.0
    change_pct: float = 0.0
    vol_ratio_val: float = 1.0

    def summary(self) -> str:
        """精简单行信号摘要"""
        parts = []
        if self.strong_buy:
            parts.append("🔥强买")
        elif self.strong_sell:
            parts.append("❄强卖")
        if self.ma_golden_cross:
            parts.append("均线金叉")
        if self.macd_golden_cross:
            parts.append("MACD金叉")
        if self.kdj_golden_cross:
            parts.append("KDJ金叉")
        if self.rsi_oversold:
            parts.append(f"RSI超卖({self.rsi_val:.0f})")
        if self.volume_breakout:
            parts.append("放量")
        if self.ma_bullish:
            parts.append("多头排列")
        if self.near_limit_up:
            parts.append("近涨停")
        return " | ".join(parts) if parts else "—"


def detect_signals(df: pd.DataFrame) -> Signals:
    """基于最近一个交易日检测所有信号"""
    s = Signals()

    if len(df) < 2:
        return s

    # 取最后两行用于交叉检测
    prev = df.iloc[-2]
    curr = df.iloc[-1]

    # ── 金叉/死叉 ──
    s.ma_golden_cross = (prev.get("ma5", 0) <= prev.get("ma20", 0) and
                         curr.get("ma5", 0) > curr.get("ma20", 0))
    s.ma_death_cross = (prev.get("ma5", 0) >= prev.get("ma20", 0) and
                        curr.get("ma5", 0) < curr.get("ma20", 0))

    s.macd_golden_cross = (prev.get("dif", 0) <= prev.get("dea", 0) and
                           curr.get("dif", 0) > curr.get("dea", 0))
    s.macd_death_cross = (prev.get("dif", 0) >= prev.get("dea", 0) and
                          curr.get("dif", 0) < curr.get("dea", 0))

    s.kdj_golden_cross = (prev.get("kdj_k", 0) <= prev.get("kdj_d", 0) and
                          curr.get("kdj_k", 0) > curr.get("kdj_d", 0))
    s.kdj_death_cross = (prev.get("kdj_k", 0) >= prev.get("kdj_d", 0) and
                         curr.get("kdj_k", 0) < curr.get("kdj_d", 0))

    # ── 超买超卖 ──
    s.rsi_val = curr.get("rsi14", 50)
    s.rsi_oversold = s.rsi_val < 30
    s.rsi_overbought = s.rsi_val > 70

    j_val = curr.get("kdj_j", 50)
    s.kdj_oversold = j_val < 0
    s.kdj_overbought = j_val > 100

    # ── 布林带 ──
    s.boll_lower_touch = (curr.get("close", 0) <= curr.get("boll_lower", 0))
    s.boll_upper_touch = (curr.get("close", 0) >= curr.get("boll_upper", 0))

    # ── 均线排列 ──
    ma5, ma10, ma20 = curr.get("ma5", 0), curr.get("ma10", 0), curr.get("ma20", 0)
    s.ma_bullish = ma5 > ma10 > ma20
    s.ma_bearish = ma5 < ma10 < ma20

    # ── 量价 ──
    s.vol_ratio_val = curr.get("vol_ratio", 1.0)
    s.change_pct = curr.get("pct_chg", 0)
    s.volume_breakout = s.vol_ratio_val > 2.0 and s.change_pct > 0
    s.volume_shrink = s.vol_ratio_val < 0.5 and s.change_pct < 0

    # ── 涨停 ──
    s.near_limit_up = s.change_pct >= 8.0

    # ── 评分 ──
    buy_score = 0
    sell_score = 0
    for cond, buy_w, sell_w in [
        (s.ma_golden_cross, 2, 0), (s.ma_death_cross, 0, 2),
        (s.macd_golden_cross, 2, 0), (s.macd_death_cross, 0, 2),
        (s.kdj_golden_cross, 1, 0), (s.kdj_death_cross, 0, 1),
        (s.rsi_oversold, 2, 0), (s.rsi_overbought, 0, 2),
        (s.ma_bullish, 2, 0), (s.ma_bearish, 0, 2),
        (s.volume_breakout, 1, 0), (s.volume_shrink, 0, 1),
        (s.boll_lower_touch, 1, 0), (s.boll_upper_touch, 0, 1),
    ]:
        if cond:
            buy_score += buy_w
            sell_score += sell_w

    s.buy_score = buy_score
    s.sell_score = sell_score
    s.strong_buy = buy_score >= 5
    s.strong_sell = sell_score >= 5

    return s
