#!/usr/bin/env python3
"""A股交易日闸门（带本地缓存，供 DSH 财经早报定时任务调用）。

用法：
    python3 check_trade_day.py            # 判断今天
    python3 check_trade_day.py 2026-10-01 # 判断指定日期

输出（stdout 单行）：
    TRADING mainland=1 hk=1   A股与港股均开市
    TRADING mainland=0 hk=1   仅港股开市（A股休市）
    TRADING mainland=1 hk=0   仅A股开市（港股休市）
    CLOSED                    两地均休市
    UNKNOWN                   无法判断（缓存缺失且联网失败）
退出码：TRADING=0, CLOSED=0, UNKNOWN=2
说明：早报在「A股 或 港股」任一开市日均生成（用户 2026-11-12 要求）。
港股假日表：HK_HOLIDAYS（2026 年，来源 gov.hk；跨年需更新）。
"""

import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("BRIEF_TRADE_DAYS_CACHE", os.path.join(HERE, "trade_days_cache.json"))
REFRESH_AFTER_DAYS = 20

# 2026 年香港公众假期（来源：https://www.gov.hk/en/about/abouthk/holiday/2026.htm；仅列外汇报价/交易日）
HK_HOLIDAYS = {
    "2026": {
        "2026-01-01", "2026-02-17", "2026-02-18", "2026-02-19",
        "2026-04-03", "2026-04-04", "2026-04-06", "2026-04-07",
        "2026-05-01", "2026-05-25", "2026-06-19", "2026-07-01",
        "2026-09-26", "2026-10-01", "2026-10-19", "2026-12-25", "2026-12-26",
    }
}


def hk_trading(d: datetime.date):
    """港股是否开市：工作日且不在香港公众假期。表缺失的年份返回 None（未知）。"""
    if d.weekday() >= 5:
        return False
    holidays = HK_HOLIDAYS.get(str(d.year))
    if holidays is None:
        return None
    return d.isoformat() not in holidays



def _load_cache():
    try:
        with open(CACHE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return set(data.get("dates", [])), data.get("updated", "")
    except Exception:
        return set(), ""


def _save_cache(dates):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated": datetime.date.today().isoformat(),
                "source": "akshare.tool_trade_date_hist_sina",
                "dates": sorted(dates),
            },
            f,
            ensure_ascii=False,
        )


def _refresh():
    import akshare as ak  # 延迟导入，缓存命中时不依赖 akshare

    df = ak.tool_trade_date_hist_sina()
    dates = {str(x)[:10] for x in df["trade_date"]}
    _save_cache(dates)
    return dates


def _cache_stale(updated):
    if not updated:
        return True
    try:
        age = (datetime.date.today() - datetime.date.fromisoformat(updated)).days
    except ValueError:
        return True
    return age > REFRESH_AFTER_DAYS


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(target)
    except ValueError:
        print(f"UNKNOWN (bad date: {target})")
        return 2

    dates, updated = _load_cache()

    # 缓存覆盖不到目标日期，或缓存过期 -> 刷新一次
    need_refresh = _cache_stale(updated) or (not dates) or (target > max(dates))
    if need_refresh:
        try:
            dates = _refresh()
            updated = datetime.date.today().isoformat()
        except Exception as exc:  # 联网/akshare 失败时退回缓存
            print(f"WARN refresh failed: {exc}", file=sys.stderr)

    if not dates:
        print("UNKNOWN")
        return 2

    d = datetime.date.fromisoformat(target)
    hk = hk_trading(d)

    # A股状态：缓存覆盖到目标日期才可信
    mainland = None
    if target <= max(dates):
        mainland = target in dates

    if mainland is None and hk is None:
        print("UNKNOWN")
        return 2
    if mainland is None:
        # A股缓存未覆盖（例如下一年）但港股表可用 → 至少能判断港股
        print(f"TRADING mainland=unknown hk={int(hk)}" if hk else "CLOSED mainland=unknown hk=0")
        return 0
    if hk is None:
        hk = mainland  # 港股表缺失年份 → 保守沿用 A股状态
    if mainland or hk:
        print(f"TRADING mainland={int(mainland)} hk={int(hk)}")
    else:
        print("CLOSED mainland=0 hk=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
