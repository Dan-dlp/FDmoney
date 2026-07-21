"""示例策略集合"""

import pandas as pd
import numpy as np

from fdmoney.strategy.base import BaseStrategy, Signal


class MACrossover(BaseStrategy):
    """双均线交叉策略"""

    name = "ma_cross"

    def __init__(self, fast: int = 5, slow: int = 20):
        self.fast = fast
        self.slow = slow

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["ma_fast"] = df["close"].rolling(self.fast).mean()
        df["ma_slow"] = df["close"].rolling(self.slow).mean()

        df["signal"] = 0
        # 金叉买
        df.loc[
            (df["ma_fast"] > df["ma_slow"])
            & (df["ma_fast"].shift(1) <= df["ma_slow"].shift(1)),
            "signal",
        ] = 1
        # 死叉卖
        df.loc[
            (df["ma_fast"] < df["ma_slow"])
            & (df["ma_fast"].shift(1) >= df["ma_slow"].shift(1)),
            "signal",
        ] = -1
        return df


class TrendFollowing(BaseStrategy):
    """趋势跟随: 突破 N 日高点买入，跌破 N 日低点卖出"""

    name = "trend_follow"

    def __init__(self, period: int = 20):
        self.period = period

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["high_n"] = df["high"].rolling(self.period).max().shift(1)
        df["low_n"] = df["low"].rolling(self.period).min().shift(1)

        df["signal"] = 0
        df.loc[df["close"] > df["high_n"], "signal"] = 1
        df.loc[df["close"] < df["low_n"], "signal"] = -1
        return df


class MeanReversion(BaseStrategy):
    """均值回归: 布林带策略。下轨买，上轨卖"""

    name = "mean_reversion"

    def __init__(self, period: int = 20, std: float = 2.0):
        self.period = period
        self.std = std

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["ma"] = df["close"].rolling(self.period).mean()
        df["std"] = df["close"].rolling(self.period).std()
        df["upper"] = df["ma"] + self.std * df["std"]
        df["lower"] = df["ma"] - self.std * df["std"]

        df["signal"] = 0
        # 突破下轨买入
        df.loc[df["close"] < df["lower"], "signal"] = 1
        # 突破上轨卖出
        df.loc[df["close"] > df["upper"], "signal"] = -1
        return df
