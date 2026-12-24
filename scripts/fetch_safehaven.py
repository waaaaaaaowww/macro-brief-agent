#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_safehaven.py — 避险配置回流国债观察（规则 AE）

指标：
  TLT/IEF/SHY 1日、5日涨跌幅（新浪美股 gb_*）
  TLT/SPY 比值的 5 日变化（资金从股向债迁移）
  10Y/2Y 美债、TIPS（来自 rates.json / tips.json）
判定：TLT 5日 > +2% 且 TLT/SPY 比值 5日 > +2% → 「避险回流国债 = 有」
用法：python3 fetch_safehaven.py
输出：safehaven.json + 单行
"""
import json, os, subprocess, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "safehaven.json")
SYMS = {"TLT": "gb_tlt", "IEF": "gb_ief", "SHY": "gb_shy", "SPY": "gb_spy"}


def quote(sym):
    out = subprocess.run(["curl", "-sS", "--max-time", "20", "-H", "Referer: https://finance.sina.com.cn",
                          f"https://hq.sinajs.cn/list={sym}"], capture_output=True)
    txt = out.stdout.decode("gbk", "replace")
    body = txt.split('="', 1)[-1].rsplit('"', 1)[0].split(",")
    # 新浪美股字段: name, price, pct, time, chg, open, high, low, 52wH, 52wL, vol, ...
    return {"price": float(body[1]), "pct": float(body[2]), "prev": float(body[1]) - float(body[4]) if body[4] else None}


def hist(sym, n=8):
    """用新浪美股日K接口取最近 n 日收盘。"""
    out = subprocess.run(["curl", "-sS", "--max-time", "20",
                          f"https://stock.finance.sina.com.cn/usstock/api/jsonp.php/var%20_=/US_MinKService.getDailyK?symbol={sym[3:].upper()}&___qn=3"],
                         capture_output=True)
    txt = out.stdout.decode("utf-8", "replace")
    try:
        data = json.loads(txt.split("(", 1)[1].rsplit(")", 1)[0])
        return [float(r["c"]) for r in data[-n:]]
    except Exception:
        return []


def main():
    res = {}
    for name, sym in SYMS.items():
        try:
            q = quote(sym)
            h = hist(sym)
            chg5 = (h[-1] / h[-6] - 1) * 100 if len(h) >= 6 else None
            res[name] = {"price": q["price"], "pct1": round(q["pct"], 2),
                         "pct5": round(chg5, 2) if chg5 is not None else None}
        except Exception as e:
            res[name] = {"error": str(e)[:80]}
    tlt, spy = res.get("TLT", {}), res.get("SPY", {})
    ratio5 = None
    if tlt.get("pct5") is not None and spy.get("pct5") is not None:
        ratio5 = round(tlt["pct5"] - spy["pct5"], 2)
    flag = bool(tlt.get("pct5") is not None and tlt["pct5"] > 2 and ratio5 is not None and ratio5 > 2)
    tips = {}
    for f in ("tips.json", "rates.json"):
        try: tips[f] = json.load(open(os.path.join(BASE, f)))
        except Exception: pass
    out = {"ok": True, "fetched_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "quotes": res, "tlt_spy_5d_diff_pct": ratio5, "signal_safehaven": flag,
           "rates": tips.get("rates.json", {}).get("us"), "tips_pct": tips.get("tips.json", {}).get("tips_pct"),
           "note": "TLT 5日>+2% 且 TLT-SPY 5日差>+2% 判「避险回流国债」；美股休市日重点看。"}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"避险回流：TLT {res.get('TLT',{}).get('pct1')}%/1d {res.get('TLT',{}).get('pct5')}%/5d，"
          f"TLT-SPY 5日差 {ratio5}%，信号={'有' if flag else '无'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
