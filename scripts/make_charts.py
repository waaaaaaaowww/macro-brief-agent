#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_charts.py — 生成沪金/沪银/智谱近期走势图（三合一 PNG），嵌入简报 PDF 与聚合站点
用法: python3 make_charts.py [输出目录=当前]
输出: charts.png（沪金+沪银+智谱三子图，近60日收盘+MA5/MA20/MA60）
token 纪律: 图表为脚本生成的二进制 PNG，不占大模型 token。
"""
import json, re, sys, os
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# 中文字体（macOS）
for f in ['/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc',
          '/System/Library/Fonts/STHeiti Medium.ttc', '/System/Library/Fonts/Arial Unicode.ttf']:
    if Path(f).exists():
        try:
            fm.fontManager.addfont(f)
            matplotlib.rcParams['font.sans-serif'] = [Path(f).stem] + matplotlib.rcParams['font.sans-serif']
            break
        except Exception:
            pass
matplotlib.rcParams['axes.unicode_minus'] = False

RAW = Path(os.environ.get('BRIEF_RAW_DIR', Path(__file__).resolve().parent.parent / 'data' / 'raw'))

def load_sina(p):
    t = open(p, encoding='utf-8').read()
    return json.loads(re.search(r'\((\[.*\])\)', t, re.S).group(1))

def ma(v, n):
    out = []
    for i in range(len(v)):
        seg = v[max(0, i - n + 1):i + 1]
        out.append(sum(seg) / len(seg))
    return out

def plot_axis(ax, closes, title, color, dates, last_label):
    x = range(len(closes))
    ax.plot(x, closes, color=color, linewidth=1.3, label='收盘')
    for n, ls in [(5, '-.'), (20, '--'), (60, ':')]:
        ax.plot(x, ma(closes, n), linewidth=0.7, linestyle=ls, alpha=0.8, label=f'MA{n}')
    ax.set_title(title, fontsize=11, fontweight='bold', loc='left')
    ax.legend(fontsize=7, ncol=4, loc='upper left', frameon=False)
    ax.grid(alpha=0.25, linewidth=0.4)
    ax.tick_params(labelsize=8)
    # 标注最新价
    ax.annotate(f'{closes[-1]:.1f}', xy=(len(closes) - 1, closes[-1]),
                fontsize=8, color=color, fontweight='bold',
                xytext=(5, 0), textcoords='offset points')
    # 日期刻度（稀疏）
    step = max(1, len(closes) // 6)
    ax.set_xticks(list(range(0, len(closes), step)))
    ax.set_xticklabels([dates[i][5:] for i in range(0, len(closes), step)], fontsize=7)

def main():
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
    outdir.mkdir(parents=True, exist_ok=True)

    au = load_sina(RAW / 'au0_daily.json')[-60:]
    ag = load_sina(RAW / 'ag0_daily.json')[-60:]
    z = json.load(open(RAW / 'zhipu_kline90.json'))['data']['hk02513']['day'][-60:]

    fig, axes = plt.subplots(4, 1, figsize=(9, 14), dpi=110)
    plot_axis(axes[0], [float(r['c']) for r in au], '沪金 AU0（元/克）', '#b45309',
              [r['d'] for r in au], 'last')
    plot_axis(axes[1], [float(r['c']) for r in ag], '沪银 AG0（元/千克）', '#0f766e',
              [r['d'] for r in ag], 'last')
    plot_axis(axes[2], [float(r[2]) for r in z], '智谱AI 02513.HK（港元）', '#0f62fe',
              [r[0] for r in z], 'last')
    # 子图4：内盘金银比（沪金元/克×1000 ÷ 沪银元/千克），差异隐含内外盘溢价
    n = min(len(au), len(ag))
    ratio = [float(au[-n + i]['c']) * 1000 / float(ag[-n + i]['c']) for i in range(n)]
    plot_axis(axes[3], ratio, '内盘金银比（沪金×1000÷沪银）· 高位=银相对弱', '#7c3aed',
              [au[-n + i]['d'] for i in range(n)], 'last')

    fig.suptitle('国内可交易品种 · 近60日走势（Kronos/缠论/蒙特卡洛交叉参考）',
                 fontsize=12, fontweight='bold', y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.98])

    out = outdir / 'charts.png'
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print(f'OK {out} {out.stat().st_size} bytes')

if __name__ == '__main__':
    main()
