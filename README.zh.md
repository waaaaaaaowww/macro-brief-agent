# Macro Brief Agent（中文说明）

**一个会给自己打分的每日宏观与衍生品简报 Agent。**

大多数「AI 看盘」项目停在漂亮的摘要。这个项目做的是真正会复利的部分：**每一条预测都写下来、拿一个傻基准（前收 ±0.75×ATR）对照打分，每一条规则修改都追溯到一个具体的预测失误。**三层动因、明确的 Kill-Switch、周/月判断——不是新闻复述。

> 不是投资建议。这是一个**让 LLM 每天给你写盘前简报时能被追责**的框架。

## 核心差异

| 项目 | 强项 | 不做什么 |
| --- | --- | --- |
| OpenBB | 开放数据平台 | 没有预测问责闭环 |
| daily_stock_analysis | LLM 分析 + 看板 + 推送 | 没有预测账本/校准 |
| TradingAgents 系 | 多智能体辩论 | 辩论 ≠ 可测量的准确率 |
| **本项目** | **预测账本、有效命中、Kill-Switch、由失误推导的规则、持仓视角** | 不做数据平台 |

## 三个关键概念

1. **有效命中（effective hit）**：区间覆盖且**宽度 ≤ 实际波幅 1.5 倍**、**上下沿各在实际高低点的 0.75 倍以内**。这条规则杀掉了「宽区间假命中」。
2. **相对基线的技术水平（skill）**：Winkler 分数 vs `前收 ± 0.75×ATR` 基准。命中率高不等于有水平。
3. **Kill-Switch**：每条深层判断配一个可观测阈值，一旦触发就必须修正。例如「TIPS 破 3.0 → 黄金下修」「解禁后首周大宗折价 >15% → 个股下修」。

## 规则来源（最值得抄的部分）

| 规则 | 内容 | 它是因为什么失误而生的 |
| --- | --- | --- |
| 有效命中 | 见上 | 宽区间「天天命中」 |
| 周/月判断 | 只给 1 周 / 1 个月；每日 1% 只作盘前附录 | 1% 日区间在非农日 0/7 |
| 事件日例外 | 非农/FOMC/CPI 前一天只作参考 + 双向条件单 | 2026-12-04 非农日 0/7 |
| 看空必须定价 | 写了「可能出货」，下沿 = 前收 − 2.5×ATR | 预警了 −13.9%，区间下沿却没写进去 |
| 概率必须取数 | 事件概率引用 CME/FRED，不得推断 | 把 FOMC 概率写成 45%，实际 94.1% |
| 自我优化日志 | 每次改规则记录：改了什么/为什么/预期/验证 | 规则变化没有审计轨迹 |
| 三层结构 | 表层 ≤1/4、中层读数、深层答「什么会终结它」 | 简报变成了昨日复述 |

## 快速开始

```bash
git clone https://github.com/waaaaaaaowww/macro-brief-agent
cd macro-brief-agent
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests

python3 scripts/ledger.py init
python3 scripts/ledger.py pred --date 2026-12-22 --asset AU0 --low 765 --high 820
python3 scripts/ledger.py actual --date 2026-12-22 --asset AU0 --open 786.84 --high 795.9 --low 777.8 --close 778.32
python3 scripts/ledger.py score --date 2026-12-22
python3 scripts/ledger.py report --days 30

python3 scripts/check_trade_day.py      # A股/港股双市场闸门
python3 scripts/futures_trend_scan.py 5 # 期货趋势/量能扫描
python3 scripts/fetch_safehaven.py      # 避险回流（TLT/SPY）
python3 scripts/fetch_equity_bond_overlap.py  # 沪深300全收益 vs 债基指数重合
python3 scripts/fetch_tips.py           # 10Y TIPS 实际利率
```

## 打包成 Agent 技能

- `prompts/SYSTEM_PROMPT.md`：通用系统提示（任意工具型模型可用）。
- `skills/macro-brief/SKILL.md`：DSH / Claude Code 技能封装。
- 可选：`anthropics/financial-services`（MIT）的 `/dcf`、`/earnings`、`/one-pager` 技能。

## 诚实的局限

- 免费数据源会断（SSL/404/换域名），本项目用缓存与「数据质量标记」显式暴露。
- 「股债重合」信号**尚未验证**（6 段样本，20 日远期均值为负）——只作研究标记。
- 1% 日区间在事件日必然失效：这是被证伪后的设计，不是 bug。

## 许可

MIT。
