#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_equity_bond_overlap.py — 股债重合性观察（规则 AD）

口径：
  股市 = 沪深300全收益指数 H00300（中证指数，含分红）
  债市 = 中证债券型基金指数 H11023（宽口径代理；若未来有「中证混合债券型二级基金指数」再替换）

指标：
  corr20     : 日收益率 20 日滚动相关
  spread_z   : log(H00300) - log(H11023) 价差的 120 日 z-score
  spread_pct : 价差在 250 日内的分位数
  drawdown   : H00300 距 250 日高点的回撤

信号（规则 AD）：
  底部观察 = corr20 >= 0.6 且 spread_z <= -1.0 且 drawdown >= 15%
  风险提示 = corr20 <= -0.3 且 spread_z >= +1.0

用法：python3 fetch_equity_bond_overlap.py [--years 3]
输出：overlap.json + 单行摘要
"""
import datetime
import json
import os
import sys

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "overlap.json")


def load_csindex(code, start, end):
    import akshare as ak
    df = ak.stock_zh_index_hist_csindex(symbol=code, start_date=start, end_date=end)
    df = df[["日期", "收盘"]].copy()
    df.columns = ["date", "close"]
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").astype(float)


def main():
    years = 6
    if "--years" in sys.argv:
        years = int(sys.argv[sys.argv.index("--years") + 1])
    end = datetime.date.today()
    start = end.replace(year=end.year - years)

    eq = load_csindex("H00300", start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
    bd = load_csindex("H11023", start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
    df = pd.concat({"eq": eq["close"], "bd": bd["close"]}, axis=1).dropna()
    if len(df) < 130:
        print(f"数据不足：{len(df)} 行")
        return 2

    ret = df.pct_change().dropna()
    corr20 = ret["eq"].rolling(20).corr(ret["bd"])
    spread = np.log(df["eq"]) - np.log(df["bd"])
    sp_z = (spread - spread.rolling(120).mean()) / spread.rolling(120).std()
    sp_pct = spread.rolling(250).apply(lambda x: (x[-1] > x).mean(), raw=True)
    dd = df["eq"] / df["eq"].rolling(250).max() - 1

    today = {
        "date": df.index[-1].strftime("%Y-%m-%d"),
        "eq_close": round(float(df["eq"].iloc[-1]), 2),
        "bd_close": round(float(df["bd"].iloc[-1]), 2),
        "corr20": round(float(corr20.iloc[-1]), 3),
        "spread_z": round(float(sp_z.iloc[-1]), 2),
        "spread_pct": round(float(sp_pct.iloc[-1]), 3),
        "drawdown": round(float(dd.iloc[-1]) * 100, 2),
    }
    bottom = (today["corr20"] >= 0.6) and (today["spread_z"] <= -1.0) and (today["drawdown"] <= -15.0)
    risk = (today["corr20"] <= -0.3) and (today["spread_z"] >= 1.0)
    today["signal_bottom"] = bool(bottom)
    today["signal_risk"] = bool(risk)

    # 历史信号回测：信号日后 20/60 交易日 H00300 收益（仅统计，不作保证）
    raw_sig = (corr20 >= 0.6) & (sp_z <= -1.0) & (dd <= -0.15)
    # 按「连续信号段」去重：每段只取第一天，避免同一底部被重复计数
    sig = raw_sig & ~raw_sig.shift(1, fill_value=False)
    fwd20 = df["eq"].shift(-20) / df["eq"] - 1
    fwd60 = df["eq"].shift(-60) / df["eq"] - 1
    hist = {
        "raw_signal_days": int(raw_sig.sum()),
        "n_episodes": int(sig.sum()),
        "fwd20_mean_pct": round(float(fwd20[sig].mean() * 100), 2) if sig.any() else None,
        "fwd60_mean_pct": round(float(fwd60[sig].mean() * 100), 2) if sig.any() else None,
        "fwd20_winrate": round(float((fwd20[sig] > 0).mean() * 100), 1) if sig.any() else None,
        "fwd60_winrate": round(float((fwd60[sig] > 0).mean() * 100), 1) if sig.any() else None,
        "unconditional_fwd20_pct": round(float(fwd20.dropna().mean() * 100), 2),
    }

    result = {"ok": True, "fetched_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
              "window_years": years, "today": today, "history": hist,
              "note": "H11023 为「中证债券型基金指数」宽口径代理；信号为统计规律，未回测确认前只作观察项。"}
    json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    t = today
    flag = "底部观察" if t["signal_bottom"] else ("风险提示" if t["signal_risk"] else "无信号")
    print(f"{t['date']} 股债重合：corr20={t['corr20']} spread_z={t['spread_z']} "
          f"分位={t['spread_pct']} 回撤={t['drawdown']}% → {flag}")
    if hist["n_episodes"]:
        print(f"历史信号段 {hist['n_episodes']} 次（原始信号日 {hist['raw_signal_days']} 天）："
              f"20日均值 {hist['fwd20_mean_pct']}%（胜率 {hist['fwd20_winrate']}%），"
              f"60日均值 {hist['fwd60_mean_pct']}%（胜率 {hist['fwd60_winrate']}%）；"
              f"全样本 20 日均值 {hist['unconditional_fwd20_pct']}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
