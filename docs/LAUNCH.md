# Launch kit — posts you can paste (中英双语)

Replace `YOUR_HANDLE` and the repo URL if the name changes.

## English — X / Twitter (thread)

1/ I built a daily macro brief agent, then noticed a problem: **it was "right" 7 days out of 7**… because its prediction bands kept getting wider.

So I built the part most AI-finance projects skip: a **forecast ledger** that scores every call against a dumb baseline and forces a rule change for every miss.

2/ The repo (MIT, small, no paid data needed):
https://github.com/waaaaaaaowww/macro-brief-agent

What's in it:
- 3-layer analysis: surface / flows / deep regime + Kill-Switch
- week & month forecast bands, not noise
- effective-hit scoring (kills wide-band fake hits)
- calendar-aware holding view (lockups, dilution, catalysts)

3/ The best part is the **rules-birthed-from-failures** table:
- warned of a top but missed −13.9% → "a sell-off warning must be priced into the lower band"
- wrote 45% when CME said 94.1% → "event probabilities must be quoted, not inferred"
- 1% daily bands scored 0/7 on payrolls → "core horizon is week/month; daily is an appendix"

4/ If you're building an LLM analyst: fork it, plug your own data, and keep it honest.
Stars/fork/PRs welcome — especially post-mortems where the framework failed. ⭐

## English — Show HN / Reddit

**Title:** Show HN: Macro Brief Agent – a forecast ledger for an LLM daily market brief

I kept asking my LLM to write a daily pre-open brief for gold, silver, index futures and an AI-stock watchlist. The summaries were nice; the accuracy was unmeasured. When I scored them, they were "7/7" because the bands were too wide.

This repo is the accountability layer: three-layer analysis with observable Kill-Switches, week/month horizon bands, and a DuckDB ledger that computes coverage, *effective hit*, Winkler and skill vs `prev_close ± 0.75×ATR`. Every rule in the prompt is traced to a real failure. Free data feeds only; MIT. Feedback welcome.

## 中文 — 即刻 / X

**标题：** 我把每日早报做成了一个「会给自己打分的」Agent

做了 40 多个交易日的宏观早报，有一天我复盘发现：模型「7/7 全中」——**因为区间越写越宽**。
于是把真正难的部分补上了：**预测账本** + **有效命中** + **相对傻基线的技术水平** + **每条规则都能追溯到一个失误**。

仓库（MIT，不依赖付费数据）：https://github.com/waaaaaaaowww/macro-brief-agent

里面最值得看的是「失误 → 规则」表：
- 预警了「拉高出货」却没把 −13.9% 写进下沿 → **看空必须定价**
- 手写 45%，而 CME 是 94.1% → **概率必须取数**
- 1% 日区间在非农日 0/7 → **核心改为周/月，日区间降级为附录**

欢迎 star/fork/提 issue——尤其欢迎「这套框架在哪次错了」的复盘。

## 中文 — V2EX / 掘金 / 知乎

**标题：** 开源一个会自我复盘的金融早报 Agent：三层动因、Kill-Switch、周/月预测 + 预测账本

（正文：上面的背景 + 3 段：为什么不是又一个 AI 看盘、怎么打分、怎么用；结尾：star 链接 + 求拍砖）

## 别做的事

- 不要宣称「预测准确率」而不给样本、区间和基线。
- 不要把它当投资建议；README 已明确写明。
- 不要一次发 10 个群。先发 2 个高质量社区（如 HN + 即刻），看反馈再调整 README。
