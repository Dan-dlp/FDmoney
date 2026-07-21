"""Tushare 数据客户端 —— 核心量化数据层。

提供:
- 复权日线 (前复权/后复权/不复权)
- 财务三表 (资产负债表/利润表/现金流量表)
- 分钟线
- 指数成分股
- 股票基本信息
"""

import pandas as pd
import tushare as ts
from pathlib import Path
from loguru import logger

from config.settings import settings


class TushareClient:
    """Tushare API 封装，带本地缓存"""

    def __init__(self):
        self._pro = ts.pro_api(settings.TUSHARE_TOKEN)
        self._cache_dir = settings.DATA_DIR / "tushare"
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    # ─── 日线行情 ───────────────────────────────────────

    def daily(
        self,
        ts_code: str,
        start_date: str | None = None,
        end_date: str | None = None,
        adj: str = "qfq",  # qfq=前复权, hfq=后复权, None=不复权
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """获取个股日线行情（复权）。

        Args:
            ts_code: 股票代码，如 '000001.SZ'
            start_date: 开始日期 'YYYYMMDD'
            end_date: 结束日期 'YYYYMMDD'
            adj: 复权类型
        """
        cache_file = self._cache_dir / f"daily_{ts_code}_{adj}.parquet"

        if use_cache and cache_file.exists():
            df = pd.read_parquet(cache_file)
            logger.debug(f"缓存命中: {cache_file}")
            return df

        params = {"ts_code": ts_code}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date

        if adj == "qfq":
            func = self._pro.daily
        elif adj == "hfq":
            func = ts.pro_bar
            params["adj"] = "hfq"
            params["freq"] = "D"
        else:
            func = ts.pro_bar
            params["adj"] = None
            params["freq"] = "D"

        df = func(**params)
        if df is not None and not df.empty:
            if "vol" in df.columns:
                df = df.rename(columns={"vol": "volume"})
            df.to_parquet(cache_file)
            logger.info(f"已缓存 {len(df)} 条日线: {cache_file}")
        return df

    # ─── 财务数据 ───────────────────────────────────────

    def income(
        self, ts_code: str, start_date: str | None = None, end_date: str | None = None
    ) -> pd.DataFrame:
        """利润表"""
        return self._pro.income(
            ts_code=ts_code, start_date=start_date, end_date=end_date
        )

    def balance_sheet(
        self, ts_code: str, start_date: str | None = None, end_date: str | None = None
    ) -> pd.DataFrame:
        """资产负债表"""
        return self._pro.balancesheet(
            ts_code=ts_code, start_date=start_date, end_date=end_date
        )

    def cashflow(
        self, ts_code: str, start_date: str | None = None, end_date: str | None = None
    ) -> pd.DataFrame:
        """现金流量表"""
        return self._pro.cashflow(
            ts_code=ts_code, start_date=start_date, end_date=end_date
        )

    # ─── 分钟线 ───────────────────────────────────────

    def minute(
        self,
        ts_code: str,
        freq: str = "5min",
        trade_date: str | None = None,
    ) -> pd.DataFrame:
        """分钟线: 1min / 5min / 15min / 30min / 60min"""
        params = {"ts_code": ts_code, "freq": freq}
        if trade_date:
            params["trade_date"] = trade_date
        return self._pro.stk_mins(**params)

    # ─── 股票基础信息 ──────────────────────────────────

    def stock_basic(self, exchange: str = "", list_status: str = "L") -> pd.DataFrame:
        """获取股票基础信息列表。

        Args:
            exchange: SSE=上交所, SZSE=深交所, ''=全部
            list_status: L=上市, D=退市, P=暂停
        """
        return self._pro.stock_basic(exchange=exchange, list_status=list_status)

    # ─── 指数成分 ──────────────────────────────────────

    def index_weight(self, index_code: str, trade_date: str | None = None) -> pd.DataFrame:
        """指数成分权重。index_code: 000300.SH(沪深300), 000905.SH(中证500) 等"""
        return self._pro.index_weight(index_code=index_code, trade_date=trade_date)

    # ─── 每日指标 ──────────────────────────────────────

    def daily_basic(
        self,
        ts_code: str | None = None,
        trade_date: str | None = None,
    ) -> pd.DataFrame:
        """每日指标: PE/PB/换手率/量比/总股本 等"""
        params = {}
        if ts_code:
            params["ts_code"] = ts_code
        if trade_date:
            params["trade_date"] = trade_date
        return self._pro.daily_basic(**params)


# 全局单例
tushare = TushareClient()
