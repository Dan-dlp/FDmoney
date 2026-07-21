#!/usr/bin/env python3
"""FDmoney CLI — 数据拉取与快速查询"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fdmoney.data.tushare_client import tushare
from fdmoney.data.free_sources import tencent_quote, limit_up_pool, limit_up_sentiment


def cmd_daily(args):
    """拉取日线数据"""
    df = tushare.daily(
        ts_code=args.code,
        start_date=args.start,
        end_date=args.end,
        adj=args.adj,
    )
    if df is not None and not df.empty:
        print(df.tail(20).to_string())
        print(f"\n共 {len(df)} 条记录")
        df.to_parquet(tushare._cache_dir / f"daily_{args.code}_{args.adj}.parquet")
        print(f"已缓存到 {tushare._cache_dir}")
    else:
        print("无数据")


def cmd_quote(args):
    """实时行情"""
    codes = args.codes.split(",")
    quotes = tencent_quote(codes)
    for code, q in quotes.items():
        print(
            f"{code} {q['name']:8s}  "
            f"现价:{q['price']:.2f}  "
            f"涨跌:{q['change_pct']:+.2f}%  "
            f"PE:{q['pe_ttm']:.1f}  "
            f"市值:{q['total_mv']:.0f}亿" if q['total_mv'] else ""
        )


def cmd_zt(args):
    """涨停板情绪"""
    pools = limit_up_pool()
    sentiment = limit_up_sentiment()

    print(f"涨停: {sentiment['zt_count']}  "
          f"炸板: {sentiment['zb_count']}  "
          f"炸板率: {sentiment['fail_rate']:.1%}  "
          f"最高连板: {sentiment['max_board']}板")
    print(f"昨涨停: {sentiment['yesterday_zt']}  "
          f"晋级率: {sentiment['promotion_rate']:.1%}")
    print(f"\n涨停池 TOP 10:")
    for i, s in enumerate(pools[:10]):
        print(f"  {s.get('c', '?'):>2}板 {s.get('n', '?'):8s} "
              f"{s.get('p', 0):.2f}  {s.get('hybk', '')}")


def cmd_stocks(args):
    """股票列表"""
    df = tushare.stock_basic()
    if df is not None:
        print(f"共 {len(df)} 只股票")
        print(df.head(30).to_string())


def cmd_finance(args):
    """财务数据"""
    df = tushare.income(ts_code=args.code)
    if df is not None and not df.empty:
        print(df.head(10).to_string())


def main():
    parser = argparse.ArgumentParser(description="FDmoney CLI")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("daily", help="拉取日线行情")
    p.add_argument("code", help="股票代码，如 000001.SZ")
    p.add_argument("--start", default=None)
    p.add_argument("--end", default=None)
    p.add_argument("--adj", default="qfq", choices=["qfq", "hfq", "none"])
    p.set_defaults(func=cmd_daily)

    p = sub.add_parser("quote", help="实时行情")
    p.add_argument("codes", help="股票代码，逗号分隔，如 600519,000001")
    p.set_defaults(func=cmd_quote)

    p = sub.add_parser("zt", help="涨停板情绪")
    p.set_defaults(func=cmd_zt)

    p = sub.add_parser("stocks", help="股票列表")
    p.set_defaults(func=cmd_stocks)

    p = sub.add_parser("finance", help="财务数据")
    p.add_argument("code")
    p.set_defaults(func=cmd_finance)

    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
