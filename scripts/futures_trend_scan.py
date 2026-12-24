#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""futures_trend_scan.py — 国内期货「趋势性 + 量能」扫描器
用途：每日早报筛选出国内期货中趋势性明显（单边上涨/下跌）且有量能支撑的品种。

筛选逻辑（客观规则，非主观）：
  趋势性：20日涨跌幅(|%) + 60日涨跌幅(|%) + MA排列一致性(MA5>MA20>MA60 或反向)
  量能  ：今日成交额(价×量, 亿元) + 量比(今日量/前5日均量) + 持仓变动
  综合分：|20日涨跌| × 0.4 + |60日涨跌| × 0.25 + 排列分(0-30) + 量能分(0-20)

用法: python3 futures_trend_scan.py [topN=5]
输出: 控制台表格 + futures_trend_scan.json（供简报引用）
"""
import sys, json, re, subprocess, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# 国内期货主力连续代码（新浪 nf_ 前缀）
CODES = {
    # 上期所/能源中心
    "AU": "沪金", "AG": "沪银", "CU": "铜", "AL": "铝", "ZN": "锌", "PB": "铅",
    "NI": "镍", "SN": "锡", "RB": "螺纹钢", "HC": "热卷", "SS": "不锈钢",
    "SC": "原油", "FU": "燃料油", "BU": "沥青", "RU": "橡胶", "SP": "纸浆",
    "AO": "氧化铝", "BR": "丁二烯橡胶",
    # 大商所
    "A": "豆一", "B": "豆二", "M": "豆粕", "Y": "豆油", "P": "棕榈油", "C": "玉米",
    "CS": "淀粉", "JD": "鸡蛋", "LH": "生猪", "L": "塑料", "PP": "聚丙烯",
    "V": "PVC", "EG": "乙二醇", "EB": "苯乙烯", "J": "焦炭", "JM": "焦煤",
    "I": "铁矿石", "PG": "LPG",
    # 郑商所
    "SR": "白糖", "CF": "棉花", "TA": "PTA", "MA": "甲醇", "FG": "玻璃",
    "OI": "菜油", "RM": "菜粕", "SA": "纯碱", "UR": "尿素", "PF": "短纤",
    "PK": "花生", "AP": "苹果", "CJ": "红枣", "SF": "硅铁", "SM": "锰硅",
    "SH": "烧碱", "PX": "对二甲苯",
    # 广期所
    "SI": "工业硅", "LC": "碳酸锂", "PS": "多晶硅",
}
OUT = Path(__file__).parent / "futures_trend_scan.json"


def fetch_realtime():
    """批量拉实时行情（1次 curl）"""
    lst = ",".join(f"nf_{c}0" for c in CODES)
    r = subprocess.run(
        ["curl", "-s", "-H", "Referer: https://finance.sina.com.cn",
         f"https://hq.sinajs.cn/list={lst}"],
        capture_output=True, timeout=30)
    txt = r.stdout.decode("gbk", errors="ignore")
    out = {}
    for line in txt.splitlines():
        m = re.match(r'var hq_str_nf_(\w+)="(.*)";', line)
        if not m:
            continue
        code = m.group(1).rstrip("0")  # RB0 → RB
        f = m.group(2).split(",")
        if len(f) < 15 or not f[0]:
            continue
        try:
            out[code] = {
                "name": f[0], "time": f[1], "open": float(f[2]), "high": float(f[3]),
                "low": float(f[4]), "last": float(f[8]), "prev_settle": float(f[10]),
                "volume": float(f[13]), "position": float(f[14]),
            }
        except (ValueError, IndexError):
            continue
    return out


def fetch_daily(code):
    """拉日K（新浪）"""
    url = ("https://stock2.finance.sina.com.cn/futures/api/jsonp.php/"
           f"var%20_=/InnerFuturesNewService.getDailyKLine?symbol={code}0")
    for attempt in range(2):
        try:
            r = subprocess.run(["curl", "-s", "--max-time", "15", url],
                               capture_output=True, timeout=20)
            t = r.stdout.decode("utf-8", errors="ignore")
            return code, json.loads(re.search(r'\((\[.*\])\)', t, re.S).group(1))
        except Exception:
            time.sleep(1)
    return code, None


def analyze(code, rt, rows):
    if not rows or len(rows) < 65:
        return None
    cl = [float(x["c"]) for x in rows]
    vol = [float(x["v"]) for x in rows]
    pos = [float(x["p"]) for x in rows]
    last = cl[-1]
    chg20 = (last / cl[-21] - 1) * 100 if len(cl) > 21 else 0
    chg60 = (last / cl[-61] - 1) * 100 if len(cl) > 61 else 0
    ma5, ma20, ma60 = sum(cl[-5:]) / 5, sum(cl[-20:]) / 20, sum(cl[-60:]) / 60
    bull = ma5 > ma20 > ma60
    bear = ma5 < ma20 < ma60
    arrange = 30 if (bull or bear) else (15 if (ma5 > ma20 and ma20 > ma60) or (ma5 < ma20 and ma20 < ma60) else 0)
    vol5 = sum(vol[-6:-1]) / 5
    vol_ratio = vol[-1] / vol5 if vol5 else 0
    # 量能口径：成交量(万手) + 量比 + 持仓变动（避免合约乘数差异导致的金额失真）
    vol_wan = vol[-1] / 1e4
    # 量能分：量比 0.8-2.0 给分，持仓变动
    vscore = min(20, max(0, (vol_ratio - 0.6) * 15))
    direction = "上涨" if (bull and chg20 > 0) else ("下跌" if (bear and chg20 < 0) else "震荡")
    score = abs(chg20) * 0.4 + abs(chg60) * 0.25 + arrange + vscore
    return {
        "code": code, "name": CODES[code], "last": last, "chg20": round(chg20, 1),
        "chg60": round(chg60, 1), "ma5": round(ma5, 1), "ma20": round(ma20, 1),
        "ma60": round(ma60, 1), "arrange": arrange, "direction": direction,
        "vol_ratio": round(vol_ratio, 2), "vol_wan": round(vol_wan, 1),
        "position_chg": round(pos[-1] - pos[-2], 0), "score": round(score, 1),
    }


def main():
    topn = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    rt = fetch_realtime()
    print(f"实时数据: {len(rt)} 个品种", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(fetch_daily, c) for c in rt]
        for f in futures:
            try:
                code, rows = f.result()
            except Exception:
                continue
            if code in rt:
                a = analyze(code, rt[code], rows)
                if a:
                    results.append(a)
    print(f"成功分析: {len(results)} 个品种\n", flush=True)

    up = sorted([r for r in results if r["direction"] == "上涨"], key=lambda x: -x["score"])
    dn = sorted([r for r in results if r["direction"] == "下跌"], key=lambda x: -x["score"])

    def show(title, arr):
        print(f"===== {title} =====")
        print(f"{'品种':<8}{'最新':>10}{'20日%':>8}{'60日%':>8}{'量比':>6}{'成交量万手':>11}{'持仓变动':>10}{'分':>7}")
        for r in arr[:topn]:
            print(f"{r['name']:<8}{r['last']:>10.1f}{r['chg20']:>8.1f}{r['chg60']:>8.1f}"
                  f"{r['vol_ratio']:>6.2f}{r['vol_wan']:>11.1f}{r['position_chg']:>10.0f}{r['score']:>7.1f}")
        print()

    show("趋势上涨 + 量能 Top", up)
    show("趋势下跌 + 量能 Top", dn)

    OUT.write_text(json.dumps({
        "scan_time": time.strftime("%Y-%m-%d %H:%M"),
        "total": len(results), "up": up[:topn], "down": dn[:topn]
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"结果已存: {OUT}")


if __name__ == "__main__":
    main()
