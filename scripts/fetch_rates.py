#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_rates.py — 美债利率矩阵客观数据抓取（2Y/5Y/10Y/30Y + 利差 + 中美利差）
用途：替代简报里"10Y 无稳定直连接口"的缺口，解决数据滞后（此前 10Y 常滞后 10-20bp，影响金银实际利率定价）。
数据源：akshare bond_gb_us_sina（美国国债收益率，日度）+ bond_china_yield（中债国债收益率）。
注意：10Y TIPS 实际收益率 akshare 无接口，需 WebFetch tradingeconomics（数据源速查已标注）。
用法: python3 fetch_rates.py
输出: 控制台 + rates.json
"""
import json, sys
from pathlib import Path
OUT = Path(__file__).parent / "rates.json"

US_SYMBOLS = {
    "US2Y": "美国2年期国债",
    "US5Y": "美国5年期国债",
    "US10Y": "美国10年期国债",
    "US30Y": "美国30年期国债",
}

def main():
    try:
        import akshare as ak
        import warnings; warnings.filterwarnings('ignore')

        # 1) 美国国债收益率矩阵
        us = {}
        us_date = None
        for key, sym in US_SYMBOLS.items():
            df = ak.bond_gb_us_sina(symbol=sym)
            us[key] = round(float(df['close'].iloc[-1]), 4)
            us_date = str(df['date'].iloc[-1])

        # 2) 中国国债收益率（拿 10Y 用于中美利差）
        cn10y = None
        try:
            cdf = ak.bond_china_yield(start_date="20260801", end_date="20260930")
            c10 = cdf[cdf['曲线名称'] == '中债国债收益率曲线']
            if len(c10):
                cn10y = round(float(c10['10年'].iloc[-1]), 4)
        except Exception:
            cn10y = None

        # 3) 派生指标
        spread_10_2 = round(us["US10Y"] - us["US2Y"], 4)          # 曲线形态（正=财政供给/陡峭，负=倒挂/衰退）
        spread_cn_us_10y = round((cn10y - us["US10Y"]) if cn10y is not None else None, 4)  # 中美10Y利差（人民币压力）

        rec = {
            "date": us_date,
            "us": us,
            "cn10y": cn10y,
            "us_10y_2y_spread": spread_10_2,
            "cn_us_10y_spread": spread_cn_us_10y,
            "tips_note": "10Y TIPS 无 akshare 接口，需 WebFetch tradingeconomics（见数据源速查）",
        }
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')

        # 控制台摘要
        print(f"美债利率矩阵（{us_date}）")
        print(f"  美 2Y={us['US2Y']}%  5Y={us['US5Y']}%  10Y={us['US10Y']}%  30Y={us['US30Y']}%")
        print(f"  美 10Y-2Y 利差={spread_10_2:+.3f}pp（{'陡峭化/财政供给' if spread_10_2 >= 0 else '倒挂/衰退预期'}）")
        if cn10y is not None:
            print(f"  中 10Y={cn10y}%  中美10Y利差={spread_cn_us_10y:+.3f}pp")
        print(f"  TIPS 提示：{rec['tips_note']}")
        print(f"已存: {OUT}")
    except Exception as e:
        print(f"ERR: {str(e)[:200]}")
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
