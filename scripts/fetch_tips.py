#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_tips.py — 10Y TIPS 实际利率（规则 C/S 的第一变量）

背景：TIPS（Treasury Inflation-Protected Securities，通胀保值国债）收益率 = 实际利率，
      是黄金定价的核心锚（金价 ≈ f(实际利率, 美元)）。2026-11-04 起 akshare 无接口，
      连续 7 日断供；本脚本用两条源补齐：

  主源：tradingeconomics 页面 meta 描述（当日/前一日更新，实测 11/11 为 2.79%）
  备源：FRED DFII10 CSV（官方，但滞后 1–2 个交易日，作交叉校验/历史）
  参考：FRED T10YIE（10 年盈亏平衡通胀），用于「名义 = 实际 + 通胀预期」校验

用法：
    python3 fetch_tips.py            # 抓取并写 tips.json
    python3 fetch_tips.py --check    # 只打印，不写文件
"""

import datetime
import json
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "tips.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"


def curl(url, timeout=25):
    return subprocess.run(
        ["curl", "-sL", "--max-time", str(timeout), url],
        capture_output=True, text=True,
    ).stdout


def from_te():
    html = curl("https://tradingeconomics.com/united-states/10-year-tips-yield")
    if not html:
        return None
    m = re.search(
        r"yield on 10 Year TIPS[^.]*?(?:rose|fell|remained|was|stands|climbed|slipped) to ([\d.]+)% on ([A-Z][a-z]+ \d{1,2}, \d{4})",
        html,
    )
    if not m:
        m = re.search(r"10 Year TIPS[^.]*?([\d.]+)% on ([A-Z][a-z]+ \d{1,2}, \d{4})", html)
    if not m:
        return None
    try:
        dt = datetime.datetime.strptime(m.group(2), "%B %d, %Y").date().isoformat()
    except ValueError:
        dt = None
    return {"tips_pct": float(m.group(1)), "date": dt, "source": "tradingeconomics"}


def fred_csv(series_id):
    txt = curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    rows = [ln.strip().split(",") for ln in txt.strip().splitlines() if ln.strip()]
    if len(rows) < 2:
        return []
    out = []
    for d, v in rows[1:]:
        try:
            out.append({"date": d, "value": float(v)})
        except ValueError:
            continue
    return out


def main():
    check_only = "--check" in sys.argv
    te = from_te()
    dfii = fred_csv("DFII10")
    t10yie = fred_csv("T10YIE")
    last_fred = dfii[-1] if dfii else None
    be = t10yie[-1] if t10yie else None

    latest = te or ({"tips_pct": last_fred["value"], "date": last_fred["date"], "source": "fred(延迟)"} if last_fred else None)
    if not latest:
        print("FAIL: 两个源都不可用")
        return 1

    lag_days = None
    if latest.get("date"):
        lag_days = (datetime.date.today() - datetime.date.fromisoformat(latest["date"])).days

    result = {
        "ok": True,
        "fetched_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "tips_pct": latest["tips_pct"],
        "tips_date": latest.get("date"),
        "source": latest["source"],
        "lag_days": lag_days,
        "fred_check": {"date": last_fred["date"], "value": last_fred["value"]} if last_fred else None,
        "breakeven_10y_pct": be["value"] if be else None,
        "breakeven_date": be["date"] if be else None,
        "note": "名义10Y ≈ TIPS + 盈亏平衡通胀；TIPS 上行=实际利率上行=黄金逆风。lag_days>1 时在简报标注「延迟」。",
    }
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if not check_only:
        json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"已存: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
