"""事件驱动回测引擎。

支持:
- 单股回测
- 多股组合回测
- 手续费/滑点
- 基准对比
"""

from dataclasses import dataclass, field
from typing import Optional

import pandas as pd
import numpy as np
from loguru import logger

from fdmoney.strategy.base import BaseStrategy, Account, Position


@dataclass
class BacktestResult:
    """回测结果"""

    total_return: float = 0.0
    annual_return: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    win_rate: float = 0.0
    total_trades: int = 0
    equity_curve: pd.Series = field(default_factory=pd.Series)
    benchmark_curve: pd.Series = field(default_factory=pd.Series)
    trades: list[dict] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"总收益: {self.total_return:+.2%}  "
            f"年化: {self.annual_return:+.2%}  "
            f"最大回撤: {self.max_drawdown:.2%}  "
            f"Sharpe: {self.sharpe_ratio:.2f}  "
            f"胜率: {self.win_rate:.1%}  "
            f"交易: {self.total_trades}"
        )


class BacktestEngine:
    """事件驱动回测引擎"""

    def __init__(
        self,
        initial_cash: float = 1_000_000,
        commission: float = 0.0003,  # 万三
        slippage: float = 0.001,     # 千一滑点
    ):
        self.initial_cash = initial_cash
        self.commission = commission
        self.slippage = slippage

    def run(
        self,
        strategy: BaseStrategy,
        df: pd.DataFrame,
        benchmark: Optional[pd.Series] = None,
    ) -> BacktestResult:
        """运行回测。

        Args:
            strategy: 策略实例
            df: OHLCV + 信号 DataFrame
            benchmark: 基准价格序列

        Returns:
            BacktestResult
        """
        df = strategy.generate_signals(df)

        account = Account(cash=self.initial_cash)
        trades = []
        equity = [self.initial_cash]
        entry_price = 0.0
        in_position = False

        for i in range(1, len(df)):
            row = df.iloc[i]
            signal = row["signal"]
            price = row["close"]

            if signal == 1 and not in_position:
                # 买入
                buy_price = price * (1 + self.slippage)
                shares = int(account.cash * 0.95 / buy_price / 100) * 100  # 整手
                if shares > 0:
                    cost = shares * buy_price * (1 + self.commission)
                    account.cash -= cost
                    account.positions[strategy.name] = Position(
                        ts_code=str(row.get("ts_code", "UNKNOWN")),
                        shares=shares,
                        avg_cost=buy_price,
                    )
                    entry_price = buy_price
                    in_position = True
                    trades.append({
                        "date": row.get("trade_date", i),
                        "action": "BUY",
                        "price": buy_price,
                        "shares": shares,
                    })
                    logger.debug(f"买入 {shares}股 @{buy_price:.2f}")

            elif signal == -1 and in_position:
                # 卖出
                sell_price = price * (1 - self.slippage)
                pos = account.positions[strategy.name]
                revenue = pos.shares * sell_price * (1 - self.commission)
                account.cash += revenue
                pnl = (sell_price - entry_price) / entry_price
                trades.append({
                    "date": row.get("trade_date", i),
                    "action": "SELL",
                    "price": sell_price,
                    "shares": pos.shares,
                    "pnl": pnl,
                })
                account.positions.pop(strategy.name)
                in_position = False
                logger.debug(f"卖出 @{sell_price:.2f} 盈亏:{pnl:+.2%}")

            # 日终净值
            pos_value = sum(
                p.market_value(price) for p in account.positions.values()
            )
            equity.append(account.cash + pos_value)

        equity_series = pd.Series(equity, index=df.index[:len(equity)])

        # 计算指标
        returns = equity_series.pct_change().dropna()
        total_return = (equity_series.iloc[-1] / self.initial_cash) - 1

        # 年化收益 (假设252个交易日)
        days = len(returns)
        annual_return = (1 + total_return) ** (252 / days) - 1 if days > 0 else 0

        # 最大回撤
        cummax = equity_series.cummax()
        drawdown = (equity_series - cummax) / cummax
        max_drawdown = drawdown.min()

        # Sharpe
        sharpe = (
            (returns.mean() / returns.std()) * np.sqrt(252)
            if returns.std() > 0
            else 0
        )

        # 胜率
        wins = [t for t in trades if t["action"] == "SELL" and t.get("pnl", 0) > 0]
        all_sells = [t for t in trades if t["action"] == "SELL"]
        win_rate = len(wins) / len(all_sells) if all_sells else 0

        # 基准曲线
        bench_curve = pd.Series(dtype=float)
        if benchmark is not None and len(benchmark) == len(df):
            bench_ret = benchmark.pct_change().fillna(0)
            bench_curve = (1 + bench_ret).cumprod() * self.initial_cash
            bench_curve.index = df.index[:len(bench_curve)]

        return BacktestResult(
            total_return=total_return,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe,
            win_rate=win_rate,
            total_trades=len(all_sells),
            equity_curve=equity_series,
            benchmark_curve=bench_curve,
            trades=trades,
        )
