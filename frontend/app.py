"""FDmoney Streamlit 前端 — 量化交易仪表盘。

使用方式:
    cd "/Users/dan/Desktop/项目/找钱"
    streamlit run frontend/app.py
"""

import sys
from pathlib import Path

# 确保项目根目录在 path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
from datetime import date

from fdmoney.scanner.engine import MarketScanner
from fdmoney.report.generator import ReportGenerator
from fdmoney.analysis.indicators import calc_all_indicators, detect_signals
from fdmoney.data.tushare_client import tushare
from fdmoney.data.free_sources import tencent_quote, limit_up_sentiment, limit_up_pool


# ═══════════════════════════════
# 页面配置
# ═══════════════════════════════
st.set_page_config(
    page_title="FDmoney 量化仪表盘",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════
# 样式
# ═══════════════════════════════
st.markdown("""
<style>
    .stApp { background: #0e1117; }
    .main-header { font-size: 2rem; font-weight: 700; color: #ffd700; }
    .signal-buy { color: #00ff88; font-weight: bold; }
    .signal-sell { color: #ff4444; font-weight: bold; }
    .metric-card {
        background: #1a1d24; border-radius: 12px; padding: 16px;
        border: 1px solid #2a2d35;
    }
    .card-green { border-left: 4px solid #00ff88; }
    .card-red { border-left: 4px solid #ff4444; }
    .card-yellow { border-left: 4px solid #ffd700; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════
# Session State Init
# ═══════════════════════════════
if "watchlist" not in st.session_state:
    st.session_state.watchlist = ["600519", "000001", "300750", "000858", "601318"]
if "scanner" not in st.session_state:
    st.session_state.scanner = MarketScanner(st.session_state.watchlist)


# ═══════════════════════════════
# 侧边栏
# ═══════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ 设置")

    # 自选股管理
    st.markdown("### ⭐ 自选股")
    new_stock = st.text_input("添加股票代码", placeholder="如 600519")
    if st.button("添加", use_container_width=True):
        code = new_stock.strip()
        if len(code) == 6 and code.isdigit():
            if code not in st.session_state.watchlist:
                st.session_state.watchlist.append(code)
                st.session_state.scanner = MarketScanner(st.session_state.watchlist)
                st.rerun()

    # 显示自选股
    for i, s in enumerate(st.session_state.watchlist):
        cols = st.columns([4, 1])
        cols[0].text(f"{s}")
        if cols[1].button("✕", key=f"del_{i}"):
            st.session_state.watchlist.pop(i)
            st.session_state.scanner = MarketScanner(st.session_state.watchlist)
            st.rerun()

    st.divider()

    # 扫描参数
    st.markdown("### 🔍 扫描设置")
    min_score = st.slider("最低买入评分", 1, 10, 3)
    top_n = st.slider("返回结果数", 5, 50, 15)

    st.divider()
    st.caption(f"FDmoney v0.2.0 | {date.today()}")


# ═══════════════════════════════
# 主页
# ═══════════════════════════════
st.markdown('<p class="main-header">💰 FDmoney 量化仪表盘</p>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["📊 仪表盘", "🔍 信号扫描", "📋 早盘报告", "🌇 收盘报告"])


# ── Tab 1: 仪表盘 ──
with tab1:
    st.markdown("### 📊 市场实时快照")

    # 涨停情绪
    try:
        sentiment = limit_up_sentiment()
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("涨停数", sentiment.get("zt_count", "?"))
        with c2:
            st.metric("炸板率", f"{sentiment.get('fail_rate', 0):.1%}")
        with c3:
            st.metric("最高连板", f"{sentiment.get('max_board', '?')}板")
        with c4:
            st.metric("晋级率", f"{sentiment.get('promotion_rate', 0):.1%}")
    except Exception as e:
        st.warning(f"市场数据获取失败: {e}")

    st.divider()

    # 自选股实时行情
    st.markdown("### ⭐ 自选股实时行情")
    try:
        quotes = tencent_quote(st.session_state.watchlist)
        if quotes:
            rows = []
            for code, q in quotes.items():
                pct = q.get("change_pct", 0)
                emoji = "🟢" if pct > 0 else ("🔴" if pct < 0 else "⚪")
                rows.append({
                    "代码": code,
                    "名称": q.get("name", "?"),
                    "现价": f"{q.get('price', 0):.2f}",
                    "涨跌": f"{emoji} {pct:+.2f}%",
                    "PE": f"{q.get('pe_ttm', 0):.1f}" if q.get("pe_ttm") else "—",
                    "换手": f"{q.get('turnover_rate', 0):.2f}%" if q.get("turnover_rate") else "—",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"行情获取失败: {e}")

    # 涨停池
    st.markdown("### 🔥 今日涨停池 TOP 10")
    try:
        zt = limit_up_pool()
        if zt:
            rows = []
            for s in zt[:10]:
                rows.append({
                    "名称": s.get("n", "?"),
                    "代码": s.get("c", "?"),
                    "涨幅": f"{s.get('p', 0):.1f}%",
                    "连板": s.get("lbc", 0),
                    "封单(万)": f"{s.get('fbt', 0)/10000:.0f}",
                    "概念": s.get("hybk", "")[:20],
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    except Exception as e:
        st.warning(f"涨停池获取失败: {e}")


# ── Tab 2: 信号扫描 ──
with tab2:
    st.markdown("### 🔍 信号扫描")

    scan_type = st.radio("扫描范围", ["自选股", "扩展扫描(自选+涨停股)"], horizontal=True)

    if st.button("🚀 开始扫描", type="primary", use_container_width=True):
        with st.spinner("扫描中..."):
            if scan_type == "自选股":
                candidates = st.session_state.scanner.scan_watchlist()
            else:
                zt_pool = limit_up_pool()
                zt_codes = [s.get("c", "") for s in zt_pool[:20]]
                all_scan = set(st.session_state.watchlist)
                for c in zt_codes:
                    if c and len(c) == 6:
                        all_scan.add(c)
                candidates = []
                for sym in list(all_scan)[:50]:
                    ts_code = f"{sym}.{'SH' if sym.startswith('6') else 'SZ'}"
                    c = st.session_state.scanner._analyze_single(ts_code)
                    if c and c.signals.buy_score >= min_score:
                        candidates.append(c)
                candidates.sort(key=lambda x: x.rank_key(), reverse=True)

            if candidates:
                st.success(f"扫描完成，共 {len(candidates)} 只有效信号")

                rows = []
                for c in candidates[:top_n]:
                    sig = c.signals
                    flags = []
                    if sig.ma_golden_cross:
                        flags.append("均线金叉")
                    if sig.macd_golden_cross:
                        flags.append("MACD金叉")
                    if sig.kdj_golden_cross:
                        flags.append("KDJ金叉")
                    if sig.volume_breakout:
                        flags.append("放量")
                    if sig.ma_bullish:
                        flags.append("多头")
                    if sig.rsi_oversold:
                        flags.append("超卖")

                    rows.append({
                        "代码": c.symbol,
                        "名称": c.name,
                        "现价": f"{c.close:.2f}",
                        "涨跌": f"{c.pct_chg:+.1f}%",
                        "评分": sig.buy_score,
                        "信号": " | ".join(flags) if flags else "—",
                        "行业": c.industry,
                    })
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                st.info("未发现符合条件的买入信号")
    else:
        st.info("点击「开始扫描」查看信号")


# ── Tab 3: 早盘报告 ──
with tab3:
    st.markdown("### 🌅 早盘报告")

    if st.button("📝 生成早盘报告", type="primary", use_container_width=True):
        with st.spinner("生成早盘报告中..."):
            try:
                generator = ReportGenerator(st.session_state.scanner)
                report = generator.morning_report()
                st.markdown(report.to_markdown())
            except Exception as e:
                st.error(f"报告生成失败: {e}")
    else:
        st.info("点击按钮生成今日早盘报告")


# ── Tab 4: 收盘报告 ──
with tab4:
    st.markdown("### 🌇 收盘报告")

    if st.button("📝 生成收盘报告", type="primary", use_container_width=True):
        with st.spinner("生成收盘报告中..."):
            try:
                generator = ReportGenerator(st.session_state.scanner)
                report = generator.closing_report()
                st.markdown(report.to_markdown())
            except Exception as e:
                st.error(f"报告生成失败: {e}")
    else:
        st.info("点击按钮生成今日收盘报告")
