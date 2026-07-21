"""策略基类 —— 所有策略的抽象父类。

子类需实现:
- generate_signals(df) → pd.DataFrame: 生成交易信号
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum

import pandas as pd
import numpy as np


class Signal(Enum):
    BUY = 1
    SELL = -1
    HOLD = 0


@dataclass
class Position:
    """持仓"""

    ts_code: str
    shares: int = 0
    avg_cost: float = 0.0

    @property
    def market_value(self, current_price: float) -> float:
        return self.shares * current_price

    @property
    def profit(self, current_price: float) -> float:
        return self.shares * (current_price - self.avg_cost)


@dataclass
class Account:
    """账户"""

    cash: float = 1_000_000  # 初始资金
    positions: dict[str, Position] = field(default_factory=dict)

    @property
    def total_value(self, prices: dict[str, float]) -> float:
        pos_value = sum(
            p.market_value(prices.get(code, 0))
            for code, p in self.positions.items()
        )
        return self.cash + pos_value


class BaseStrategy(ABC):
    """策略基类"""

    name: str = "base"

    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """根据日线数据生成信号。

        Args:
            df: 包含 OHLCV 的 DataFrame
        Returns:
            DataFrame 增加 'signal' 列 (1=buy, -1=sell, 0=hold)
        """
        ...

    def calculate_returns(self, df: pd.DataFrame) -> pd.Series:
        """计算策略收益率序列"""
        df = df.copy()
        df["ret"] = df["close"].pct_change()
        df["strategy_ret"] = df["signal"].shift(1) * df["ret"]
        return df["strategy_ret"].fillna(0)
