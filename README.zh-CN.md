# mono-elsevier-review

[![tests](https://github.com/siyuan307/mono-elsevier-review/actions/workflows/tests.yml/badge.svg)](https://github.com/siyuan307/mono-elsevier-review/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

[![English](https://img.shields.io/badge/Language-English-blue.svg)](README.md)
[![简体中文](https://img.shields.io/badge/Language-简体中文-red.svg)](README.zh-CN.md)

[English](README.md) | **简体中文**

这是一个用于 **Elsevier 期刊审稿全流程模拟** 的 skill，面向 Qoder / Claude Code 风格的智能体。它把一篇稿件放进模拟编辑部流水线：期刊解析 → 编辑初筛 → 审稿人配人 → 独立审稿子代理 → 问题级聚合 → 按用户语言生成决定邮件与审稿人报告。

> English introduction: A journal-agnostic **Elsevier desk-screening + external-review simulation skill** for Qoder / Claude Code-style agents. It turns a manuscript into a simulated editorial pipeline: journal resolution → desk screening → reviewer assignment → isolated reviewer agents → issue-level aggregation → adaptive-language decision email and reviewer reports.

## 目录

- [为什么做这个项目](#why)
- [功能概览](#features)
- [流程](#pipeline)
- [快速开始](#quick-start)
- [仓库结构](#layout)
- [脚本与命令](#scripts)
- [编辑初筛](#desk)
- [审稿人配人与审稿](#review)
- [决策政策](#decision)
- [输出](#outputs)
- [配置与期刊 pack](#configuration)
- [安全与限制](#safety)
- [开发与测试](#development)
- [作者与引用](#authors)
- [许可证](#license)

<a id="why"></a>
## 为什么做这个项目

稿件准备通常停在“投稿后等审稿意见”。这个 skill 把编辑流程提前到投稿之前，让作者能提前看到：

- 稿件在目标 Elsevier 期刊能否通过 **编辑初筛**；
- 一个 **同领域、同水平审稿人池** 会真正挑出什么问题；
- 哪些问题是 **决定性的**，哪些只是小问题，哪些只是表达问题；
- 真实的 **决定邮件** 长什么样，包括编辑的判断理由；
- 真实投稿需要哪些文件、哪些格式不能用于真实投稿——这与“初筛输入格式”分开处理。

这个 skill 刻意做成期刊无关：它在线解析目标期刊，读取该刊官方 Aims & Scope 与 Guide for Authors，生成本次 run 专用的期刊 pack。没有硬编码期刊白名单，也没有默认期刊。

<a id="features"></a>
## 功能概览

| 模块 | 作用 |
|---|---|
| 期刊解析 | 通过 Crossref 解析期刊并只保留 Elsevier 记录；处理精确匹配、别名、模糊候选与未找到 |
| 编辑初筛 | 技术预检、投稿包检查、Scope 证据、学术初筛，以及 `Desk Reject / Return to Author / Send for Review` |
| 硬性限额 | 页数、参考文献、摘要、标题、关键词、highlights 限额超限时直接桌拒，不分期刊级别 |
| 投稿合规 | cover letter 问题、作者/CRediT 一致性与建议项；缺利益冲突声明会提示正式投稿必须提交，其余声明/文件缺失只作建议 |
| 真实投稿提示 | 输入格式不作为拒稿理由；输出显式列出真实投稿不接受的格式与必需文件 |
| 审稿人池 | 同 broad field、同水平、同一评审表；顶刊至少 5 份完成报告 |
| 审稿人隔离 | 每位审稿人在 fresh-context 子代理中运行，只读自己的 packet |
| 证据契约 | 全文覆盖记录、稳定 issue key、最强反证复核；硬校验证据非空与 major ≤16 |
| 报告结构 | 主报告：summary/significance/strengths/major（≤16）/questions/rationale；minor 并入同一份单人审稿报告 |
| 编辑取证审计 | 审稿报告冻结后独立执行七层一致性审计；审计发现不冒充审稿人共识 |
| 问题级聚合 | 问题矩阵、冲突检测、R_adj 追加、污染检查、编辑审计纳入；不按票数决定 |
| 决策政策 | Elsevier 大修窗口按 1 个月计；工作量 >30 天 → 拒稿重投；无法挽救 → 拒稿 |
| 自适应交付 | 按用户语言只输出一种版本；Markdown 与 Word 同时交付，只有明确要求时才输出双语 |
| 发现来源 | 每条审稿意见都说明如何发现：检查材料、使用方法、观察结果、反证检查与结论 |
| 自然审稿风格 | 反防御性、人类化审稿表达；冻结前风格 pass＋确定性 lint，不改变证据与决定 |
| 安全 | 仅作模拟；skill 内不硬编码真实刊名；不包含真实稿件数据；审稿人身份为模拟 |

<a id="pipeline"></a>
## 流程

```text
Stage 0    期刊解析（Crossref，仅 Elsevier）
Stage 0.5  询问是否启用编辑初筛
Stage 1    编辑初筛 → Desk Decision → 向用户报告
Stage 1.5  初筛报告 gate：进入 Stage 2 前必须询问，Desk Reject 也提供显式覆盖选项
Stage 2    审稿人配人（同领域 / 同水平池）
Stage 3    独立审稿子代理（fresh context，隔离 packet，覆盖记录 + 反证复核）
Stage 3.5  冻结后编辑取证审计 → 问题级聚合 + 冲突 / R_adj 判断
Stage 4    按用户语言生成决定邮件 + 含发现来源的单人审稿报告
Stage 5    修回计划 + point-by-point 回复（可选）
Stage 6    再审（可选）
Stage 7    终审报告（可选）
```

编辑初筛和审稿人审稿被刻意分开：先向用户报告初筛结论；只有初筛结果为 `Send for Review` 且用户明确确认后，才进入审稿人审稿。

<a id="quick-start"></a>
## 快速开始

### 1. 作为 skill 安装

克隆仓库，把目录放到 Qoder / Claude Code 风格客户端能发现 skill 的位置，或通过客户端安装：

```bash
git clone https://github.com/siyuan307/mono-elsevier-review.git
cd mono-elsevier-review
python -m pip install -r requirements.txt
```

### 2. 跑回归测试

```bash
python -m unittest discover -s tests -v
```

### 3. 触发 skill

使用以下触发词之一：

`Elsevier 审稿`、`爱斯维尔审稿`、`模拟审稿`、`预审`、`送审`、`大修`、`小修`、`拒稿`、`拒稿重投`、`审稿意见回复`、`response letter`。

skill 会先询问目标期刊，再询问是否启用编辑初筛。启用初筛时，先生成 Desk Decision 并向用户报告；只有送审且用户确认后，才继续审稿人审稿。

<a id="layout"></a>
## 仓库结构

```text
SKILL.md                          主 skill 指令与阶段定义
README.md                         英文 README
README.zh-CN.md                   中文 README（与本文件结构、内容一一对应）
AUTHORS.md                        作者姓名、邮箱、GitHub 主页
CITATION.cff                      引用元数据（GitHub “Cite this repository”）
LICENSE                           MIT 许可证
requirements.txt                  完整功能所需的可选 Python 依赖
.gitattributes / .gitignore       跨平台换行与忽略文件
.github/workflows/tests.yml       CI：Python 3.10 与 3.12 跑 unittest
assets/
  journal-packs/_template.json    通用期刊 pack 模板（没有默认期刊）
  desk-decision.schema.json       Desk Decision JSON schema
  reviewer-output.schema.json     审稿人结构化输出 schema
  forensic-audit.schema.json      冻结后编辑取证审计 schema
  forensic-audit-template.json    编辑取证审计模板
  reviewer-pool-template.json     审稿人池模板
  review-bundle.schema.json       双语决定邮件 bundle schema
  review-bundle-template.json     双语 bundle 模板
references/
  journal-matching.md             期刊首问、别名、模糊匹配与消歧
  journal-editor-setup.md         官方 Guide/Aims 抓取、SSO/CAPTCHA fallback、pack 状态
  desk-screening.md               编辑初筛设计与决策矩阵
  desk-decision-reasons.md        桌拒理由库
  scope-screening.md              Scope 证据与近 12 个月发文核验
  elsevier-workflow.md            Elsevier 流程、决定矩阵、周期
  reviewer-pool.md                同质审稿人池、人数规则、JIF 校准
  reviewer-protocol.md            隔离、审稿 prompt、输出、冲突仲裁
  review-style.md                 反防御性、人类化审稿风格指南
  evidence-audit.md               覆盖记录、反证复核、冻结后编辑取证审计
  output-templates.md             初筛/外审/决定/修回各阶段模板
scripts/
  resolve_journal.py              在线期刊解析（Crossref → Elsevier）
  preflight_desk.py               确定性技术预检
  forensic_audit.py               编辑取证审计校验与渲染
  aggregate_reviews.py            问题级聚合与冲突报告
  render_desk_decision.py         单语言编辑决定信（Markdown + Word）
  render_review_docs.py           在 md格式/word格式 中生成决定邮件与审稿人报告
  review_style_lint.py            渲染前的防御性/AI 腔检查闸门
tests/
  test_*.py                       回归测试
  fixtures/                       合成 fixture 与占位期刊
evaluation/
  run_evaluation.py               金标行为评测脚本
  cases.json                      合成审稿质量用例
```

<a id="scripts"></a>
## 脚本与命令

### 期刊解析

```bash
python scripts/resolve_journal.py "期刊全名或缩写" --json
```

输出 `auto / confirm / select / web / none` 与 Elsevier 候选。skill 不维护本地期刊白名单。

### 技术预检

```bash
python scripts/preflight_desk.py manuscript.pdf \
  --pack 01_desk/journal_pack.json \
  --journal "Journal Full Name" \
  --submission-dir "包含 cover letter / declarations / CRediT / agreement / highlights 的目录" \
  --highlights Highlights.docx \
  --out 01_desk/preflight_zh.md
```

预检支持 PDF / DOCX / TeX / Markdown / TXT，检查：

- 正文提取与结构；
- 标题、摘要、关键词、参考文献、图/表；
- 页数/参考文献/摘要/标题/关键词/highlights 限额；
- cover letter 问题（启发式，缺失不阻断）；
- 作者名单与 CRediT 一致性（启发式）；
- 投稿包文件与作者协议建议；
- 利益冲突声明正式投稿必交提醒，其余声明与数据可用性只作建议；
- 硬限额汇总（`HARD-LIMIT`）；
- 输入格式提示（`SOURCE-FORMAT`，永不作为拒稿理由）。

### 初筛决定渲染

```bash
python scripts/render_desk_decision.py 01_desk/desk_decision.json \
  --out-dir deliverables/初筛 --lang auto
```

按用户语言生成一个 `editor_decision.md` 和 `editor_decision.docx`；决定理由、初筛说明与真实投稿注意事项全部合并其中。

### 冻结后编辑取证审计

```bash
python scripts/forensic_audit.py 03_round1/aggregation/forensic_audit.json \
  --out-dir 03_round1/aggregation
```

校验并渲染独立的编辑取证审计；审计发现与审稿人共识分开。

### 审稿聚合

```bash
python scripts/aggregate_reviews.py 03_round1 \
  --out 03_round1/aggregation \
  --journal "Journal Full Name" \
  --level "L5" \
  --audit 03_round1/aggregation/forensic_audit.json
```

生成 `review_matrix.json`、`contradiction_report.json`、`editor_brief_zh.md`；传入 `--audit` 时纳入编辑审计发现。阻断性审计在写完报告后返回退出码 3。脚本会忽略 `reviewer*_bundle.json`；bundle 放在 `03_round1/bundles/`。

### 决定邮件渲染

```bash
python scripts/render_review_docs.py 04_decision_r1/decision_email.json \
  --out-dir deliverables/独立审稿 --lang auto
```

生成 `md格式/` 与 `word格式/` 两个目录；每个目录包含一份决定邮件和每位审稿人各一份报告。单人报告合并 major/minor 意见，并为每条意见展示“发现来源”。

<a id="desk"></a>
## 编辑初筛

编辑初筛是模拟处理编辑的评估，不是完整外审。

1. **技术预检**：可提取性、必备章节、限额、声明、投稿包一致性。
2. **Scope**：官方 Aims & Scope + 同一期刊近 12 个月发文；只有官方 scope 不符且近期 0 篇相似时才可因 scope 桌拒。
3. **学术初筛**：novelty、完整性、方法/主张、意义、清晰度、文章类型、伦理。
4. **Desk Decision**：`Desk Reject`、`Return to Author` 或 `Send for Review`；理由必须证据锚定。

初筛为 `Desk Reject` 时，skill 必须显式询问用户是结束，还是覆盖初筛结论继续外审。覆盖原因会记录在 `00_intake.md`，原初筛结论与决定信始终保留。

硬性限额（页数、参考文献、摘要/标题/关键词、highlights 条数/字符）超限是直接桌拒触发点，不会降级为“退回改格式”。缺利益冲突声明会提示正式投稿必须提交，但不阻断初筛；其余声明、CRediT、Author Agreement、cover letter、highlights 等缺失只作建议。只有已核实的作者身份/贡献矛盾或诚信问题才可按 compliance/ethics 桌拒。

真实投稿文件提示只用于输出：它告诉作者真实投稿不接受的格式（例如只给 PDF 作为主稿源文件）以及真实投稿需要哪些文件，不进入拒稿理由。

<a id="review"></a>
## 审稿人配人与审稿

- **同领域 / 同水平**：同一轮所有审稿人共享 broad field、reviewer level 与评审表；不分配“方法/统计/应用”角色，不预设攻击点、语气或严苛度。
- **人数**：非顶刊至少 3 份完成报告；顶刊（L4/L5 或 JIF ≥8）至少 5 份。Guide 最低人数更高时以 Guide 为准。邀请模拟：非顶刊 4–6 人，顶刊 8–10 人。
- **JIF 校准**：L1 <2.5；L2 2.5–4.9；L3 5.0–7.9；L4 8.0–11.9；L5 ≥12.0。level 只改变审查深度，不改变审查范围。中科院/JCR 分区只作元数据，不决定人数或水平。
- **隔离**：每位审稿人必须是 fresh-context 子代理；审稿人看不到 desk decision、preflight、编辑笔记、其他 packet 或其他审稿意见。无法启动子代理时停止，不在同一上下文模拟多份审稿。
- **覆盖与反证**：每位审稿人提交全文覆盖记录；每条 major/fatal 意见带稳定 `issue_key` 和最强反证复核。
- **主报告 cap**：每位审稿人主报告最多 16 条 major。上限不是配额；可以更少，甚至没有。聚合器会拒绝超限或证据为空的报告。
- **编辑取证审计**：审稿报告冻结后，编辑独立检查算术、指标边界、文表图一致性、聚合单位、来源与泄漏、离散度与敏感性、可复现性。审计必须绑定审稿报告的期刊、轮次和稿件版本；阻断发现会设置 `decision_blocked` 并返回退出码 3。
- **审稿人池门禁**：L1–L3 至少 3 份完成报告，L4–L5 至少 5 份；全池必须同水平、同期刊、同稿件版本。
- **发现来源**：每条 major/fatal 意见记录如何发现、检查了哪些材料、观察到什么，以及如何处理反证。
- **单人一份报告**：major 与 minor 意见合并到同一份审稿人报告；minor 不进入决定邮件。
- **结构化 bundle**：每位审稿人写入 `reviewerN_bundle.json`，每条意见包含 `text` 与 `discovery`；编辑据此构建决定邮件和单人报告，不虚构内容。
- **聚合**：问题级证据矩阵、冲突、污染检查与 R_adj 追加；不做平均分，不做简单多数。

<a id="decision"></a>
## 决策政策

默认决定集合：

- **Accept** — 极罕见；只有所有审稿人都 Recommend Accept 且没有 major/fatal 遗留问题。
- **Minor Revision** — 没有 major/fatal；文字/格式/澄清级修改。
- **Major Revision** — 存在 major issue，但编辑/AI 估算所需工作可在 **Elsevier 1 个月（30 天）大修窗口** 内完成。
- **Reject and Resubmit** — 研究仍有潜力，但所需工作超过 30 天（重跑核心实验、重新收集数据、改变中心主张或重写中心论证）；作者按新稿重新投稿。
- **Reject** — fatal 缺陷、无潜力、伦理/scope 问题，或修回不值得再走一轮外审。

Stage 4 的工作量评估（`04_decision_r1/workload_assessment_zh.md`）列出必须完成的工作项、估计人日/周，以及是否在 30 天内。审稿人推荐是输入，不是票数；编辑改判必须在编辑总评中说明理由。

<a id="outputs"></a>
## 输出

一次典型 run 会生成：

```text
00_intake.md
01_desk/                 # 内部：期刊 pack、预检、决定 JSON、初筛备忘
02_assignment/           # 内部：审稿人池、台账、packet、配人备忘
03_round1/               # 内部：审稿 JSON、bundle、聚合、取证审计
04_decision_r1/          # 内部：工作量评估与决定 bundle
05_revision/（可选）
06_round2/（可选）
07_final/（可选）
deliverables/
  初筛/
    editor_decision.md
    editor_decision.docx
  独立审稿/
    md格式/
      decision_email.md
      reviewer_1.md
      ...
    word格式/
      decision_email.docx
      reviewer_1.docx
      ...
```

只有 `deliverables/` 是用户交付。默认按用户语言输出；只有明确要求双语时，文件名才加 `_en`／`_zh`。

<a id="configuration"></a>
## 配置与期刊 pack

每次 run 从目标期刊官方 Aims & Scope 与 Guide for Authors 生成自己的 `journal_pack.json`。从 `assets/journal-packs/_template.json` 开始；不要复用其他期刊的 pack。

主要字段：

- 期刊身份、ISSN、scope URL、`guide_status`；
- 影响因子、指标来源/日期、`review_model`、Guide 最低审稿人数；
- 页数/参考文献/摘要/标题/关键词/highlights 限额；
- 必备声明、必备章节、参考文献风格、图表要求；
- `cover_letter_required` 与 `cover_letter_questions`；
- `submission_file_requirements`；
- 数据可用性与 GenAI 声明政策。

Guide 被 403/SSO/CAPTCHA 拦截时，skill 会使用官方 Shop 页、期刊主页，或在内置浏览器打开同一官方 URL；记录 `guide_status`，不编造规则。

<a id="safety"></a>
## 安全与限制

- 这是 **模拟与投稿准备工具**，不是真实编辑决定，也不隶属于 Elsevier。
- “Elsevier” 是其所有者的商标，这里只用于描述被模拟的流程。
- 审稿人身份、邀请记录、审稿人池与决定均为模拟；不对应任何真实个人。
- 仓库不包含真实刊名、真实稿件、审稿人身份或投稿数据。
- 本工具不替代真实编辑、真实同行评审系统或期刊政策。
- Crossref、出版社页面等外部取据依赖网络，可能被阻断；skill 记录 fallback 与 `unverified` 状态，不编造规则。
- Stage 3 依赖子代理能力；客户端无法启动 fresh-context 子代理时，skill 会停止，不会在同一上下文写多份审稿意见。

<a id="development"></a>
## 开发与测试

```bash
python -m unittest discover -s tests -v
python evaluation/run_evaluation.py evaluation/cases.json --out evaluation/latest.json
```

测试覆盖：

- 期刊解析与歧义处理；
- 技术预检（PDF/DOCX/TeX/Markdown、首页 front matter、参考文献、highlights、投稿包、作者一致性）；
- 初筛决定渲染（桌拒/退回/送审、compliance、硬限额、附加触发项、advisory、Word）；
- 审稿证据契约（覆盖记录、issue key、反证复核、证据非空、major ≤16）；
- 冻结后编辑取证审计的校验、渲染与聚合接入；
- 审稿聚合（推荐分布、事实冲突、R_adj 触发、污染检查）；
- 自适应语言的决定邮件与审稿人报告渲染（发现来源、MD/Word 目录、拒稿重投）；
- 反防御性审稿风格 lint 与渲染门禁；
- 行为评测指标（问题召回、误报、证据完整性）；加 `--enforce` 后，阈值不达标会返回非零退出码。

CI 通过 `.github/workflows/tests.yml` 在 Python 3.10 与 3.12 上运行同一套测试。

<a id="authors"></a>
## 作者与引用

- **Siyuan Zhao** — 1744929915@QQ.com — [GitHub @siyuan307](https://github.com/siyuan307)
- **Haiming Li** — lihaiminglanlan@outlook.com — [GitHub @lihaiming116](https://github.com/lihaiming116)

见 [AUTHORS.md](AUTHORS.md) 与 [CITATION.cff](CITATION.cff)。如在学术工作中使用本 skill，请按 `CITATION.cff` 引用。

<a id="license"></a>
## 许可证

MIT。见 [LICENSE](LICENSE)。
