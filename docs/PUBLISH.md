# 上传与仓库设置指南（中文）

目标：把本目录原样推上 GitHub，并把它设置成一个「容易被搜到、容易被 fork」的仓库。

## 0. 先在本机验证（1 分钟）

```bash
cd macro-brief-agent
python3 -m unittest discover -s tests          # 应显示 Ran 7 tests ... OK
python3 -m compileall -q scripts briefscore    # 无输出=通过
git config user.name  || git config --global user.name  "你的名字"
git config user.email || git config --global user.email "你的邮箱"
```

## 1. 创建空仓库（二选一）

**A. 网页（推荐，最稳）**
1. 打开 https://github.com/new
2. Repository name：`macro-brief-agent`
3. Description（可直接复制）：
   `A daily macro & derivatives brief agent that keeps score: three-layer analysis, Kill-Switches, week/month forecasts, and a forecast ledger measured against a naive baseline.`
4. 选择 **Public**；**不要**勾选 Add README / .gitignore / license（本目录已经带了）。
5. 点 **Create repository**。

**B. gh CLI（若已登录）**

```bash
gh auth status || gh auth login
gh repo create macro-brief-agent --public \
  --description "A daily macro & derivatives brief agent that keeps score" \
  --source=. --remote=origin --push
```

## 2. 推上去

```bash
cd macro-brief-agent
git init                       # 若尚未初始化
git add -A
git commit -m "feat: initial public release (forecast ledger + three-layer rules)"
git branch -M main
git remote add origin https://github.com/waaaaaaaowww/macro-brief-agent.git
git push -u origin main
```

> 如果此前已经 `git remote add` 过，用 `git remote set-url origin ...` 覆盖。

## 3. 仓库设置（About / Topics / 选项）

点仓库右上角 ⚙️ **Settings**，或主页右侧 **About** → 铅笔：

- **Description**：同上。**Website**：可留空，或做一个 GitHub Pages 落地页（见 §6）。
- **Topics**（建议 12 个，全部小写、连字符）：
  `macro-economics` `finance` `forecasting` `ai-agent` `llm` `quantitative-finance`
  `futures` `stock-market` `china` `deepseek` `dsh` `forecast-scoring`
  再加：`duckdb` `calibration`（最多 20 个，别堆太多无关的）。
- **Features**：勾选 **Discussions**（用来发"每周复盘"贴）、**Issues**。Wiki 可关。
- **Pin**：Profile 页面选 "Customize your pins" → 把这个仓库置顶（新项目最需要曝光）。
- **Social preview**：Settings → General → Social preview，上传 `assets/social-preview.png`（本仓库已生成，1280×640）。
- **README**：仓库主页会直接显示 `README.md`；中文说明在 `README.zh.md`，可在顶部加链接互相跳转。
- **CI**：推送后 `.github/workflows/ci.yml` 会自动跑 `unittest`；确认 Actions 里是绿色，README 的 CI 徽章才会亮。

## 4. 发一个 Release（增加可信度）

```bash
git tag -a v0.1.0 -m "v0.1.0: forecast ledger + rules derived from misses"
git push origin v0.1.0
```

然后在 GitHub → Releases → Draft a new release → 选 v0.1.0 → 粘贴 `CHANGELOG.md` 的内容 → Publish。
（可选）勾上 "Set as latest release"。

## 5. 第一次发内容（拿星的关键）

- **Discussion** "Weekly forecast review"：贴一份真实复盘（做对了什么、错了什么），这是本项目最独特的内容。
- 开 3 个 **good first issue**：
  1. Add a free data source with fallback + data-quality flag
  2. Add a calibration curve for event probabilities
  3. Add post-mortem where the scoring framework failed
- README 首屏保持：一句话定位 → 截图/示例 → 差异化表 → 10 秒 Quickstart → "if useful, a star helps"（可在 README 末尾加一行，但不要过度乞求）。
- 发布文案直接用 `docs/LAUNCH.md`（中英双语，按平台裁剪）。

## 6. （可选）落地页

仓库 → Settings → Pages → Source 选 `main` 分支 `/docs` 目录（若你愿意放静态页）。
没有前端也可先用 README 当落地页；不必为它写 React。

## 7. 维护节奏

- 每个 PR 必须跑 CI；每周至少一条 commit（修复/文档/复盘都算）。
- 每月更新 `CHANGELOG.md`；把「哪条规则被验证/推翻」写进 Release notes。
- 别把 API Key、持仓截图、个人数据提交进仓库（`.gitignore` 已挡住 `.env`/`*.duckdb`）。

## 8. 提交前自检清单

- [ ] `unittest` 通过、Actions 绿
- [ ] README 里有项目截图（`examples/charts.png`）
- [ ] Topics 已填、Description 已填、Social preview 已上传
- [ ] License = MIT，Release v0.1.0 已发
- [ ] 无个人路径（`grep -r "/Users/" .` 无结果）、无密钥
- [ ] Discussions 已开，第一条 Weekly review 已发
