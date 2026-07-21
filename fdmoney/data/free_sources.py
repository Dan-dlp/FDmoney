"""免费数据源层 —— 借鉴 a-stock-data 架构。

基于免费公开 API，不依赖任何第三方数据平台。
数据源优先级：通达信(mootdx) / 腾讯(不封IP) → 东财(独有数据，已内置限流)

提供：
- 实时行情 (腾讯财经 → PE/PB/市值/换手)
- K线 (通达信 mootdx → 多周期)
- 资金流 (东财 → 主力/大单/中单/小单)
- 龙虎榜 (东财 → 席位+净买额)
- 涨停板 (东财 → 涨停池/炸板池/连板梯队)
"""

import time
import random
import requests
from pathlib import Path
from typing import Any
from loguru import logger

# ─── 东财防封：统一限流入口 ────────────────────────────

_em_session = requests.Session()
_em_session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://data.eastmoney.com/",
})
_last_em_call = 0.0
_MIN_INTERVAL = 1.2  # 东财限流间隔


def em_get(url: str, params: dict | None = None, timeout: int = 15) -> dict:
    """东财统一 GET 请求，内置串行限流 + 随机抖动"""
    global _last_em_call
    elapsed = time.time() - _last_em_call
    if elapsed < _MIN_INTERVAL:
        jitter = random.uniform(0, 0.5)
        time.sleep(_MIN_INTERVAL - elapsed + jitter)

    resp = _em_session.get(url, params=params, timeout=timeout)
    _last_em_call = time.time()

    if resp.status_code != 200:
        logger.warning(f"东财返回 {resp.status_code}: {url[:80]}")
        return {}

    data = resp.json()
    if isinstance(data, dict) and data.get("rc") == 0:
        return data
    return data


# ─── 腾讯实时行情 ─────────────────────────────────────

def tencent_quote(codes: list[str]) -> dict[str, dict[str, Any]]:
    """腾讯财经实时行情。不封IP，优先使用。

    返回字段: price, change_pct, pe_ttm, pb, total_mv, circ_mv, turnover_rate,
              high, low, volume, amount, high_limit, low_limit
    """
    # 腾讯格式: sh600519, sz000001
    tx_codes = []
    for c in codes:
        if c.startswith("6"):
            tx_codes.append(f"sh{c}")
        else:
            tx_codes.append(f"sz{c}")

    url = "https://qt.gtimg.cn/q=" + ",".join(tx_codes)
    resp = requests.get(url, timeout=10)
    resp.encoding = "gbk"

    result = {}
    for line in resp.text.strip().split("\n"):
        if "=" not in line or line.startswith("v_"):
            continue
        raw = line.split("=")[1].strip('";\n')
        fields = raw.split("~")
        if len(fields) < 45:
            continue

        code = fields[2]  # 如 600519
        result[code] = {
            "name": fields[1],
            "price": float(fields[3]) if fields[3] else None,
            "change_pct": float(fields[32]) if fields[32] else None,
            "pe_ttm": float(fields[39]) if fields[39] else None,
            "pb": float(fields[46]) if len(fields) > 46 and fields[46] else None,
            "total_mv": float(fields[45]) if len(fields) > 45 and fields[45] else None,
            "circ_mv": float(fields[44]) if len(fields) > 44 and fields[44] else None,
            "turnover_rate": float(fields[38]) if fields[38] else None,
            "high": float(fields[33]) if fields[33] else None,
            "low": float(fields[34]) if fields[34] else None,
            "volume": float(fields[36]) if fields[36] else None,
            "amount": float(fields[37]) if fields[37] else None,
            "high_limit": float(fields[47]) if len(fields) > 47 and fields[47] else None,
            "low_limit": float(fields[48]) if len(fields) > 48 and fields[48] else None,
        }
    return result


# ─── 通达信 K线 (mootdx) ──────────────────────────────

def mootdx_kline(code: str, frequency: int = 9, start: int = 0, count: int = 200) -> list[dict]:
    """通达信 K线（不复权）。

    Args:
        code: 如 '600519'
        frequency: 9=日线, 3=周线, 4=月线, 8=1分钟, 7=5分钟, 0=15分钟
        start: 起始位置
        count: 条数
    """
    from mootdx.quotes import Quotes

    market = 1 if code.startswith("6") else 0
    client = Quotes.factory(market=market)
    try:
        bars = client.bars(symbol=code, frequency=frequency, start=start, offset=count)
        return bars.to_dict("records") if len(bars) > 0 else []
    except Exception as e:
        logger.error(f"mootdx kline 失败 {code}: {e}")
        return []


# ─── 东财涨停板 ───────────────────────────────────────

def limit_up_pool(date: str | None = None) -> list[dict]:
    """涨停池：连板数、几天几板、封板资金、炸板次数、行业"""
    url = "https://push2ex.eastmoney.com/getTopicZTPool"
    params = {
        "ut": "7eea3edcaed734bea",
        "pageSize": 200,
        "sort": "fbt",
        "fid": "fbt",
        "po": 1,
    }
    if date:
        params["date"] = date
    data = em_get(url, params)
    return data.get("data", {}).get("pool", [])


def limit_up_sentiment(date: str | None = None) -> dict:
    """涨停情绪: 炸板率、连板高度、晋级率"""
    try:
        pool_zt = em_get(
            "https://push2ex.eastmoney.com/getTopicZTPool",
            {"ut": "7eea3edcaed734bea", "pageSize": 500, "sort": "fbt", "fid": "fbt", "po": 1},
        )
        pool_zb = em_get(
            "https://push2ex.eastmoney.com/getTopicZBPool",
            {"ut": "7eea3edcaed734bea", "pageSize": 200, "sort": "fbt", "fid": "fbt", "po": 1},
        )
        pool_yzt = em_get(
            "https://push2ex.eastmoney.com/getTopicYzPool",
            {"ut": "7eea3edcaed734bea", "pageSize": 200, "sort": "fbt", "fid": "fbt", "po": 1},
        )

        zt = pool_zt.get("data", {}).get("pool", []) if isinstance(pool_zt, dict) else []
        zb = pool_zb.get("data", {}).get("pool", []) if isinstance(pool_zb, dict) else []
        yzt = pool_yzt.get("data", {}).get("pool", []) if isinstance(pool_yzt, dict) else []

        n_zt = len(zt)
        n_zb = len(zb)
        n_yzt = len(yzt)

        fail_rate = n_zb / (n_zt + n_zb) if (n_zt + n_zb) > 0 else 0
        max_board = max((int(c.get("c", 0) or 0) for c in zt if isinstance(c, dict)), default=0)
        surge_count = sum(1 for c in yzt if isinstance(c, dict) and c.get("fbt", 0))
        promotion_rate = surge_count / n_yzt if n_yzt > 0 else 0

        return {
            "zt_count": n_zt,
            "zb_count": n_zb,
            "fail_rate": round(fail_rate, 4),
            "max_board": max_board,
            "yesterday_zt": n_yzt,
            "promotion_rate": round(promotion_rate, 4),
        }
    except Exception as e:
        logger.warning(f"涨停情绪获取失败: {e}")
        return {"zt_count": 0, "zb_count": 0, "fail_rate": 0, "max_board": 0, "yesterday_zt": 0, "promotion_rate": 0}


# ─── 东财龙虎榜 ───────────────────────────────────────

def dragon_tiger_board(code: str, date: str | None = None) -> list[dict]:
    """个股龙虎榜 + 买卖席位 TOP5"""
    url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    params = {
        "reportName": "RPT_DAILY_BILLBOARD_DETAILSNEW",
        "columns": "ALL",
        "sortTypes": -1,
        "sortColumns": "SECURITY_CODE",
        "filter": f'(SECURITY_CODE="{code}")',
        "pageSize": 10,
    }
    if date:
        params["filter"] = f'(SECURITY_CODE="{code}")(TRADE_DATE="{date}")'
    data = em_get(url, params)
    return data.get("result", {}).get("data", [])


# ─── 东财资金流 ───────────────────────────────────────

def fund_flow_minute(code: str) -> dict:
    """个股分钟级资金流: 主力/大单/中单/小单"""
    market = 1 if code.startswith("6") else 0
    url = "https://push2.eastmoney.com/api/qt/stock/fflow/kline/get"
    params = {
        "lmt": 0,
        "klt": 1,
        "secid": f"{market}.{code}",
        "fields1": "f1,f2,f3,f7",
        "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63",
    }
    data = em_get(url, params)
    return data.get("data", {})
