"""风控模块 —— 仓位管理、止损止盈、回撤控制。

职责:
- 单笔最大仓位限制
- 单笔最大亏损止损
- 回撤熔断
"""

from dataclasses import dataclass


@dataclass
class RiskLimits:
    """风控参数"""

    max_position_pct: float = 0.3    # 单股最大仓位 30%
    max_daily_loss: float = 0.05     # 日最大亏损 5%
    max_drawdown: float = 0.20       # 最大回撤熔断 20%
    stop_loss: float = 0.08          # 个股止损 -8%
    take_profit: float = 0.25        # 个股止盈 +25%
    max_position_count: int = 5      # 最多持有股票数


class RiskManager:
    """风控管理器"""

    def __init__(self, limits: RiskLimits | None = None):
        self.limits = limits or RiskLimits()

    def check_position_size(
        self,
        buy_amount: float,
        total_capital: float,
    ) -> bool:
        """检查仓位是否超限"""
        return buy_amount / total_capital <= self.limits.max_position_pct

    def check_stop_loss(
        self,
        avg_cost: float,
        current_price: float,
    ) -> bool:
        """检查是否触发止损"""
        pnl = (current_price - avg_cost) / avg_cost
        return pnl <= -self.limits.stop_loss

    def check_take_profit(
        self,
        avg_cost: float,
        current_price: float,
    ) -> bool:
        """检查是否触发止盈"""
        pnl = (current_price - avg_cost) / avg_cost
        return pnl >= self.limits.take_profit

    def check_drawdown_breach(
        self,
        current_drawdown: float,
    ) -> bool:
        """检查是否触发回撤熔断"""
        return abs(current_drawdown) >= self.limits.max_drawdown
