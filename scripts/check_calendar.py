#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_calendar.py — 日期/星期/交易日本自检（规则：文中出现的星期必须与日期一致）

用法：
    python3 check_calendar.py               # 今天
    python3 check_calendar.py 2026-11-20    # 指定日期
输出单行：<date> 星期X 交易日=Y 下一交易日=<date>（周末/节假日自动跳过）
"""
import datetime
import json
import os
import sys

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trade_days_cache.json")
WEEK = "一二三四五六日"


def load_days():
    try:
        return set(json.load(open(CACHE, encoding="utf-8")).get("dates", []))
    except Exception:
        return set()


def main():
    d = datetime.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat())
    days = load_days()
    cur = d + datetime.timedelta(days=1) if d.isoformat() in days else d
    while cur.isoformat() not in days and (cur - d).days < 30:
        cur += datetime.timedelta(days=1)
    nxt = cur.isoformat() if cur.isoformat() in days else "UNKNOWN"
    print(f"{d.isoformat()} 星期{WEEK[d.weekday()]} 交易日={'Y' if d.isoformat() in days else 'N'} 下一交易日={nxt}")


if __name__ == "__main__":
    main()
