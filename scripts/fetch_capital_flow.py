#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_capital_flow.py — 客观资金面数据抓取（南向资金 + 南北向汇总），供简报引用
用途：替代简报里"南向资金暂无最新数据"的缺口，减少 WebSearch 依赖（规则I：检索轮次封顶）。
用法: python3 fetch_capital_flow.py
输出: 控制台 + capital_flow.json
"""
import json, sys
from pathlib import Path
OUT = Path(__file__).parent / "capital_flow.json"

def main():
    try:
        import akshare as ak
        import warnings; warnings.filterwarnings('ignore')
        df = ak.stock_hsgt_fund_flow_summary_em()
        # 筛选南向（港股通）与最新交易日
        d = df.copy()
        latest = d['交易日'].max()
        d = d[d['交易日'] == latest]
        south = d[d['资金方向'] == '南向']
        north = d[d['资金方向'] == '北向']
        rec = {
            "date": str(latest),
            "south_total_yi": round(float(south['成交净买额'].sum()), 2) if len(south) else None,
            "south_detail": {str(r['板块']): round(float(r['成交净买额']), 2) for _, r in south.iterrows()},
            "north_total_yi": round(float(north['成交净买额'].sum()), 2) if len(north) else None,
        }
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f"交易日 {rec['date']}")
        print(f"南向净买入合计: {rec['south_total_yi']} 亿港元  {rec['south_detail']}")
        print(f"北向净买入合计: {rec['north_total_yi']} 亿元")
        print(f"已存: {OUT}")
    except Exception as e:
        print(f"ERR: {str(e)[:150]}")
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
