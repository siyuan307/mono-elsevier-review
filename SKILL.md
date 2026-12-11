---
name: mono-elsevier-review
description: Elsevier 期刊审稿全流程模拟与预审：编辑初筛（desk reject/退回/送外审，硬限额不分刊级直拒）、按期刊 Guide 与影响因子建立同质审稿人池（非顶刊首轮最少 3 人、顶刊至少 5 人）、独立子代理外审（主报告 major ≤16，minor 单独“额外需要注意”）、结构化问题级聚合、冻结后编辑取证审计与冲突追加、汇总决定（大修/小修/拒稿/拒稿重投；Elsevier 大修窗口按 1 个月，AI 估算工作量超期走拒稿重投）、修回 point-by-point response 与再送审。初筛与外审分阶段：初筛完成后先报告，送审需用户确认。用于用户想模拟 Elsevier 审稿、投稿前压力测试、虚拟审稿人、写审稿报告/决定信，或拿到真实审稿意见后写回复信。启动时先交互询问意向期刊，支持全名/缩写/模糊匹配与多候选消歧。触发词：Elsevier 审稿、爱斯维尔审稿、模拟审稿、预审、送审、大修、小修、拒稿、拒稿重投、审稿意见回复、response letter。
---

# Elsevier 审稿全流程模拟

## Overview

把一篇稿件放进模拟的 Elsevier 编辑部流水线：编辑初筛 → 按 Guide/IF 建同质审稿人池 → 独立子代理外审 → 问题级聚合与冲突追加 → 编辑决定 → 修回回复 → 再送审 → 终审报告。审稿人同领域、同水平、同一评审表，不分配互补画像；差异来自独立阅读，不来自预设偏好。每个阶段产出两份**完整、独立**的对外报告（内部 JSON/聚合文件除外）：英文正式稿（`_en.md`）与中文完整稿（`_zh.md`）。中文稿不是摘要，是可单独阅读、单独执行的完整版本。

## 三种模式

| 模式 | 触发说法 | 行为 |
|---|---|---|
| `full` 全流程 | "模拟审稿全流程""投稿前预审这篇稿子" | 按 Stage 0.5 分支：启用初筛走 Stage 1 → 1.5 报告/确认；仅当用户确认送审后才走 Stage 2–7。跳过初筛也要先报告并询问是否进入外审。默认 1 轮外审 + 1 轮再审（用户确认后） |
| `stage` 单环节 | "只做编辑初筛""帮我出三份审稿意见""写决定信" | 只执行指定阶段，前后阶段不自动补 |
| `real` 真实意见 | "这是期刊返回的意见""帮我回审稿意见" | 解析真实决定信/意见 → 回信 + 修订计划；不虚构外审、不改写原意见 |

> 三种模式都先执行 Stage 0；`real` 模式若决定信已写明期刊，仍需向用户确认后再继续。

## Stage 0 意向期刊识别（强制第一步）

拿到稿件后的第一个用户交互必须是期刊确认，不得先做摘要、初筛或追问其他参数。

1. **首问**：若触发消息未明确给出期刊，立即用交互式提问工具（Qoder/Claude Code：`AskUserQuestion`）询问：
   **“请输入你的意向期刊（全名、缩写或关键词均可）”**
   用户通过 Other/自定义输入作答。可从稿件标题/摘要静默生成 2–3 个快捷候选，但不得预设答案。
2. **在线解析**：按 `references/journal-matching.md` 执行；优先运行
   `python scripts/resolve_journal.py "<输入>" --json`
   脚本查询 Crossref 期刊库、只保留 Elsevier 记录，读取 `decision`（auto / confirm / select / web / none）与候选。没有本地刊名表，适用于 Elsevier 全部期刊。
3. **分支**：
   - `auto`（精确全名）→ 直接锁定，并在回复中用一句话说明。
   - `confirm`（唯一缩写/别名/模糊候选）→ 用一次交互确认全名与出版社。
   - `select`（多个候选）→ **再次弹出交互选择**（最多 3 个候选 + Other），每个候选显示全名、常用缩写、学科；用户选定后锁定。
   - `web` / `none` → 联网检索（ScienceDirect 期刊主页、ISSN 门户）；找到 1 个则确认，多个则选择，仍无则请用户给全名、ISSN 或主页链接。
   - 命中非 Elsevier 期刊 → 告知本流程仅覆盖 Elsevier，询问是否仍要继续；继续则记录“偏离”。
4. **落库**：在 `00_intake.md` 写入 `## Journal Resolution`：原始输入、匹配路径、置信度、确认全名、出版社、ISSN、官方主页、分区及来源版本。后续阶段只使用确认后的全名。
5. **期刊计量与审稿校准**：记录官方 JIF（无则 `impact_factor_status: unverified`）与分区。JIF 用于审稿人水平校准；分区只作期刊元数据，**不决定审稿人数或审稿人水平**。中科院分区表末版为 2025.3（2026-09-30 起停止更新），无对应版本时按最近版本或 JCR 折算，必须标注来源与版本。

## Stage 0.5 是否启用编辑初筛（Desk Screening）

期刊锁定后、进入 Intake 前，先问用户是否启用编辑初筛。**必须等待用户明确回答，不得默认启用或默认跳过。**

| 用户选择 | 行为 |
|---|---|
| **启用** | 执行 Stage 1：技术预检 → Scope → 学术初筛 → Desk Decision。`Desk Reject` / `Return to Author` 报告后结束；`Send for Review` 先进入 Stage 1.5 报告并询问用户，确认后才进入 Stage 2。 |
| **不启用** | **完全跳过 Stage 1**：不跑 preflight、不做 Scope 检索、不生成 Desk Decision/分析文档，直接进入 Stage 1.5：报告已跳过初筛，并询问用户是否进入审稿人审稿；确认后才进入 Stage 2。 |

- **full 模式**：用交互式提问工具询问：
  - question：`是否启用编辑初筛（Desk Screening）？`
  - options：`启用（推荐）` / `跳过，直接进入外审准备`
- **stage 模式**：用户已点名要初筛时跳过此问，直接进入文件清单；点名其他阶段时不启用初筛。
- **real 模式**：默认不启用；用户想做投稿前初筛时，按 stage 模式处理。

### 启用后

告知用户提供以下文件（有则给路径/附件，没有的注明“无”）：

| 文件 | 要求 | 说明 |
|---|---|---|
| **manuscript** | 必需 | 主稿 PDF / DOCX / TeX / Markdown；多文件时指明主文件 |
| **abstract** | 建议 | 已包含在主稿中则不单独索要；缺失不阻断初筛 |
| **highlights** | 建议/按刊要求 | 3–5 条，通常每条 ≤85 字符；缺失只标记 |
| **cover letter** | 建议/按刊要求 | 说明 novelty、fit、未一稿多投；缺失不阻断初筛 |
| **title page / 作者信息** | 建议/随稿件提供 | 单盲可随稿件；双盲提供匿名版 |
| **figures / tables** | 建议 | 与主稿分开且影响判断时提供 |
| **supplementary** | 建议 | 有补充材料、数据集或代码时提供 |
| **declarations** | 利益冲突声明正式投稿必须提交；初筛缺失只标记 | funding / data & code availability / ethics / AI use / author contributions 等其余声明全部作为建议与特别注意，不强制、不阻断、不桌拒 |

- **期刊绑定**：后续的 journal pack、Scope 检索、最近 12 个月发文核验、信件中的 `<journal>`，全部使用 Stage 0 锁定的期刊全名；不得套用任何示例、上一次 run 或其他期刊的 pack。
- **编辑角色**：从此刻起以该刊 Handling Editor 身份工作。先按 `references/journal-editor-setup.md` 抓取该刊 Aims & Scope + Guide for Authors + 投稿清单，建/更新该刊 pack，再进入 Intake/Stage 1。官方页 403/JS 空页时**先用内置浏览器渲染同一官方 URL**（`in-app-browser`），不要先让用户提供 Guide；仍失败才标 `guide_status: unverified`，不得编规则。
- 若用户在触发消息中已提供文件，直接列“已收到/仍缺”清单，不重复索要。
- 至少收到 **manuscript** 才开始 Stage 1；abstract/highlights/cover letter 等缺失只记录并在建议中提醒，不阻塞初筛。
- 利益冲突声明是正式投稿必交项；缺失时 preflight 只标 FLAG，初筛继续，必须在报告和 Real Submission File Advisory 中提醒“正式投稿必须提交”。其余 declarations 项目一律作为建议/特别注意。
- 文件收齐或确认缺失后，写入 `00_intake.md` 的 `## Desk Screening Input`：开关、文件路径、缺失项、用户说明。
- 不要把全文贴进对话；优先让用户给文件路径/附件。
- 如果用户只想做初筛、不想继续外审：Stage 1 完成后结束，不进入 Stage 2。

### 跳过

- 在 `00_intake.md` 记录 `desk_screening: skipped`，不生成 Desk Decision，不运行 Stage 1、preflight 或 Scope 核验。
- 仍要补**最小期刊元数据**供外审配人：JIF、`min_reviewers`、review model（单盲/双盲）；不写 Scope 结论，不做 novelty 初筛。
- JIF 不可得时：非顶刊按 L3/3 人；用户明确说明是顶刊时按至少 5 人，标 `impact_factor_status: unverified`。
- 在 Stage 1.5 报告“已跳过编辑初筛”，并询问用户是否进入审稿人审稿；用户确认后才进入 Stage 2。
- 不再重复询问是否初筛。

## 启动信息（Intake）

开始前确认，缺失项（期刊除外）可先按合理默认推断，并在 `00_intake.md` 记录假设：

- 稿件文件：Stage 0.5 已收集；这里只确认主文件与补充材料，不重复索要
- 编辑初筛：Stage 0.5 已记录启用/跳过；启用时文件清单见 `00_intake.md` 的 `## Desk Screening Input`
- 目标期刊：已由 Stage 0 交互锁定，这里只引用，不再询问或默认推断
- 期刊 JIF 与分区（JIF 用于审稿人水平校准；分区仅作元数据，依据须标注来源与版本）
- 文章类型（Research Article / Review / Short Communication / Letter）
- 审稿模式（单盲 / 双盲——双盲时审稿意见不得引用作者姓名与单位）
- 英文写作现状（作者自评或样段）
- 再审轮次上限（默认 2 轮）
- 输出目录（默认稿件同目录下 `elsevier-runs/`）
- 审稿人数覆盖值（可选；默认 `max(3, Guide minimum)`，首轮不少于 3 人）
- 审稿人水平覆盖值（可选；默认按 JIF 校准，见 `reviewer-pool.md`）

期刊锁定后，其余 Intake 项可一次性打包确认（≤4 问）；可用默认值的项直接标注默认值，避免逐项追问。

## 运行目录

```
<output>/elsevier-runs/<YYYYMMDD>-<slug>/
├── 00_intake.md                       # 内部工作记录：参数、假设、Journal Resolution、desk_screening 开关与文件清单、稿件摘要
├── 01_desk/
│   ├── journal_pack.json                       # 本次期刊的官方规则 pack（从 Stage 0 期刊官网生成）
│   ├── preflight_zh.md                         # 技术预检内部记录（脚本输出）
│   ├── desk_decision.json                      # 结构化初筛结论（理由码/证据；渲染器输入）
│   ├── screening_en.md  screening_zh.md        # 初筛备忘（Scope 卡、学术评估、Decision Ledger）
│   ├── decision_letter_en.md  decision_letter_zh.md       # 拒稿/退回：英文信 + 中文全信
│   ├── desk_reject_analysis_zh.md             # 仅 Desk Reject：中文详细分析
│   └── send_for_review_letter_en.md  send_for_review_letter_zh.md  # 仅送审时生成
├── 02_assignment/
│   ├── reviewer_pool.json                     # 同质审稿人池与 JIF 校准
│   ├── reviewer_ledger.json                   # 邀请/接受/完成/替换与累计记录
│   ├── packets/
│   │   ├── R1/  R2/  R3/ ...                  # 每人一个隔离 packet（稿件/pack/表单/schema）
│   ├── assignment_en.md  assignment_zh.md      # 编辑部内部配人备忘（模拟）
├── 03_round1/
│   ├── reviewer1.json  reviewer2.json ...      # 结构化审稿输出（聚合脚本输入）
│   ├── bundles/reviewer1_bundle.json ...       # 双语 summary/comments/additional_notes（决定邮件输入；聚合脚本忽略）
│   ├── reviewer1_en.md  reviewer1_zh.md        # 每位审稿人的主报告（major ≤16）
│   ├── reviewer1_en.docx  reviewer1_zh.docx    # 同内容 Word
│   ├── reviewer1_additional_notes_en/zh.md     # Minor issues：额外需要注意（不进决定邮件）
│   ├── reviewer1_additional_notes_en/zh.docx   # 同内容 Word
│   ├── reviewer2_en.md  reviewer2_zh.md ...
│   └── aggregation/
│       ├── review_matrix.json                  # 问题级矩阵
│       ├── forensic_audit.json                 # 冻结后编辑取证审计（与审稿人共识分开）
│       ├── forensic_audit_zh.md                # 编辑审计可读报告
│       ├── contradiction_report.json           # 冲突/R_adj 触发/污染检查/审计发现
│       └── editor_brief_zh.md                  # 编辑用中文简报
├── 04_decision_r1/
│   ├── workload_assessment_zh.md               # 修回工作量评估（Elsevier 1 个月窗口 -> Major / Reject and Resubmit）
│   ├── decision_email.json                     # 双语 bundle：编辑总评 + 各 Reviewer 意见
│   ├── decision_email_en.md  decision_email_zh.md
│   └── decision_email_en.docx  decision_email_zh.docx
├── 05_revision/
│   ├── plan_en.md  plan_zh.md                  # 逐条修订计划
│   └── response_en.md  response_zh.md          # point-by-point 回信
├── 06_round2/
│   ├── reviewer1.json  reviewer2.json ...      # 再审结构化输出
│   ├── reviewer1_en.md  reviewer1_zh.md ...
│   ├── reviewer1_en.docx  reviewer1_zh.docx ...
│   ├── aggregation/                            # 再审冲突报告
│   ├── decision_email.json                     # 再审双语 bundle
│   ├── decision_email_en.md  decision_email_zh.md
│   └── decision_email_en.docx  decision_email_zh.docx
└── 07_final/
    └── report_en.md  report_zh.md
```

文件名、编号与标题在 EN/ZH 两版中严格一一对应，便于对照。

## Stage 1 编辑初筛（Desk Screening → Desk Decision）

以 **Stage 0 锁定期刊的 Handling Editor** 身份执行三层初筛。产出是 **Desk Decision（初筛决定）**，不是外审后的 First Decision。完整检查表与判定见 `references/desk-screening.md`。仅在 Stage 0.5 选择启用时执行；跳过则记录 `desk_screening: skipped`，进入 Stage 1.5 报告并询问是否送审。

进入 Stage 1 前，先按 `references/journal-editor-setup.md` 抓取该刊官方 Aims & Scope + Guide for Authors + 投稿清单，更新该刊 pack；直接抓取 403 时用内置浏览器渲染同一官方 URL 读取正文，仍失败才标 `guide_status: unverified`。`guide_status` 不是 `verified` 时只做通用检查，期刊特定规则标 SKIP/INFO，不得编造。

### 1.1 技术预检（先跑，确定性）

在本 skill 目录运行：

```bash
python scripts/preflight_desk.py <manuscript> \
  --pack 01_desk/journal_pack.json \
  --journal "<Stage 0 full name>" \
  --submission-dir "<cover letter / declarations / CRediT / agreement / highlights folder>" \
  --highlights <highlights file> \
  --cover-letter <optional> --declarations <optional> \
  --credit <optional> --author-agreement <optional> \
  --out 01_desk/preflight_zh.md
```

`--highlights` 可选；有 highlights 文件就传，没有时由 pack 的 `highlights_required` / 限额报 FAIL/FLAG。`--submission-dir` 会自动发现 cover letter / declarations / CRediT / author agreement / highlights；作者一致性、cover letter 问题、作者协议、包级声明会在 preflight 中单独报告。**缺利益冲突声明只标 FLAG 并提醒正式投稿必须提交；其余声明、CRediT、Author Agreement 等缺失只作 INFO 建议，不阻断、不桌拒。** **输入格式（PDF/DOCX/TeX/MD/TXT）不构成拒稿理由**；PDF 只出 `SOURCE-FORMAT` INFO，真实投稿源文件要求写入 Real Submission File Advisory。

- **每次 run 用本次期刊新建 `01_desk/journal_pack.json`**：复制 `assets/journal-packs/_template.json`，按 Stage 0 锁定的期刊官方 Aims & Scope / Guide for Authors 填写；`--journal` 会校验 pack 的 `journal` 与 Stage 0 全名一致。不得套用任何示例、其他刊或上一次 run 的 pack。
- pack 可填：`title_chars_max`、`keywords_min/max`、`references_max`、`abstract_words_max`、`pages_max`、`highlights_*`、`structured_abstract`、`required_sections`、`reference_style`、`figure_requirements`、`supplementary_policy`、`cover_letter_required`。`review_model: double-blind` 会自动启用匿名检查。
- 没有 pack 时可省略 `--pack`，声明/限额只会报 FLAG/INFO。
- 支持 PDF / DOCX / TeX / Markdown / TXT；PDF 文本提取失败会明确 `SKIP`，不得当通过。
- 处理 `FAIL / FLAG / INFO / SKIP`：FAIL 是确定硬伤；FLAG 需人工确认；SKIP 必须在 screening 备忘录里补查，禁止静默通过。`STMT` / `ANON` / `REF-CITED` 是文本启发式，命中与未命中都要人工确认。
- 技术预检不判断 scope、novelty、科学质量。可修复的格式/声明问题通常 `Return to Author`；诚信/身份泄露/不可修复问题通常 `Desk Reject`。
- `preflight_zh.md` 是内部技术记录；摘要结论写进 `screening_en.md` / `screening_zh.md`。

### 1.2 Scope 核验（必须联网取据）

期刊锁定后，不得凭印象判断 scope，也不能只看官方 scope 文本：

1. 从稿件题目/摘要/关键词提取 2–5 个检索词（如 `image fusion`、`state space model`、`complex scenes`）。
2. 在 **Stage 0 锁定的那个期刊**的官方站检索最近 12 个月（窗口 = 投稿日前 12 个月；ScienceDirect journal search / 最新 issue / Online First），记录匹配：标题、日期、DOI/URL、是否 special issue。不得用其他刊的近期文章作为本刊 scope 证据。
3. 判定：
   - **≥1 篇明确相似**（同核心主题/方法/应用）→ `in-scope`，scope 不得作为桌拒理由。
   - **0 篇相似** → 再结合官方 Aims & Scope 与 Guide for Authors 判 `adjacent` / `out-of-scope`；scope 理由必须附“检索词 + 窗口 + 0 结果”记录。
   - 只有 special issue 匹配 → 可判 `in-scope`，标注“special issue evidence”。
4. 在 `screening_en.md` / `screening_zh.md` 写 **Journal Scope Profile** + **Recent Publication Check** 表 + **Scope Fit Matrix**；结论用 `in-scope` / `adjacent` / `out-of-scope`。
   - `out-of-scope`（且 0 相似）→ 可单独 Desk Reject，并给转投方向。
   - `adjacent`（且 0 相似）→ 编辑裁量：新颖性强可送审，否则拒稿。
   - `in-scope` → 继续学术初筛。
   官方 scope 取不到时标注“未核验”；最近 12 个月发文检索未做时，不得判 scope 不符。

### 1.3 学术初筛（只判“是否值得送外审”）

- **Novelty**：从摘要/引言/贡献列表提取 1–3 条核心贡献；每条做近 2–3 年定向检索（OpenAlex / Semantic Scholar / arXiv / Crossref，至少 2 个来源），填“贡献—最近前作（DOI/URL/日期）—Delta—verdict—confidence”表。只有读到前作原文并逐点对比才能判 `insufficient`；检索不到只能记 `unverified`，不得据此桌拒。
- **Completeness**：是完整研究还是初步观察；设计、开发、测试/评估是否闭环；对照、消融、统计、数据是否足以支撑主张。
- **Method / Claims**：方法是否可复现、统计是否规范、结论是否被数据支持；只标“致命到不值得送审”的问题，细节留给外审。
- **Significance / Readership**：对目标刊读者的重要性；是否只是小扩展、切香肠、边际增量；期刊容量与选择性也是初筛因素。
- **Clarity / Contribution**：题目、摘要、图、结论能否让编辑在短时间内看清问题、方法、贡献；英语是否可读。
- **Article Type / Ethics**：文章类型是否符合期刊收录；抄袭、重复投稿、图像/文本授权、作者身份、利益冲突、数据可用性。
- 每项给稿件锚点；负面结论必须有证据，不得只写“不适合本刊”。

### 1.4 Desk Decision 与审计

| 技术预检 | Scope | 学术初筛 | 常见决定 |
|---|---|---|---|
| 纯技术/排版 FAIL 且可修复（非硬限额） | 任意 | — | `Return to Author` |
| **硬限额 FAIL**（页数/参考文献/摘要/标题/关键词/highlights 超限） | 任意 | — | **`Desk Reject`（`hard_limit`）；不分刊级** |
| 已核实作者身份/贡献矛盾、伪造或其他诚信问题 | 任意 | — | `Desk Reject`（compliance / ethics）；缺声明/缺文件不适用 |
| FAIL 不可修复/诚信问题 | 任意 | — | `Desk Reject` |
| 通过 | out-of-scope | — | `Desk Reject`（scope）+ 转投方向 |
| 通过 | in-scope / adjacent | novelty 不足（有证据） | `Desk Reject`（novelty） |
| 通过 | in-scope / adjacent | 不完整/方法致命缺陷 | `Desk Reject`（quality） |
| 通过 | in-scope | 新、完整、有意义 | `Send for Review` |
| 通过 | adjacent | 新且强 | `Send for Review`（编辑裁量，注明范围风险） |

在 screening 备忘录写 **Decision Ledger**：reason category、稿件证据、官方来源、confidence、decision。决定前把 Ledger 给用户确认；确认后：

1. 写 `01_desk/desk_decision.json`：`journal` 必须是 Stage 0 锁定的期刊全名；渲染前与 `00_intake.md` 的 `Journal Resolution` 全名核对，不一致就停止。按 `references/desk-decision-reasons.md` 从初筛结果选主因（1 个）+ 次因（最多 2 个），填 `evidence / where / source / confidence / finding_zh / fixes_zh`。理由自动选，不写死 novelty；`format` 单独出现只能 `Return to Author`；**页数/参考文献/摘要/标题/关键词/highlights 等硬限额超标用 `hard_limit` 作主因，不分刊级直接 Desk Reject**；已核实的作者身份/贡献矛盾或诚信问题用 `compliance` / `ethics`；缺利益冲突声明只标记并提醒正式投稿必须提交，其余声明与文件缺失只进建议，不得作为桌拒理由。**其余已核实触发点写入 `additional_triggers`，决定信和桌拒分析必须逐条写全，不得只列主因+次因。**
2. 运行：
   `python scripts/render_desk_decision.py 01_desk/desk_decision.json --out-dir 01_desk [--docx]`
   `--docx` 可选；环境缺少 `python-docx` 时只生成 Markdown，并在交付中注明 Word 未生成。
3. 输出：
   - `Desk Reject` → `decision_letter_en.md`（英文信）+ `decision_letter_zh.md`（完整中文信）+ `desk_reject_analysis_zh.md`（中文详细分析，R1/R2 与信件理由段对应）。
   - `Return to Author` → 英文信 + 中文全信，无分析文档。
   - `Send for Review` → `send_for_review_letter_en.md` + `_zh.md`；不复用样例中的真实 tracking UUID、微信签名链接或编辑部签名。
   - 含 `submission_file_advisory` 时生成 `submission_file_advisory_en.md` / `_zh.md`；`--docx` 时上述 Markdown 均生成同名 `.docx`。
4. 每个 Desk Decision 输出还必须包含 **Real Submission File Advisory（真实投稿文件提示）**：本 skill 接受 PDF / DOCX / TeX / Markdown / TXT 作为审阅输入，**上传格式不构成拒稿理由**；但必须显式告诉用户哪些格式不能用于真实投稿、真实投稿需要哪些文件（可编辑源文件、单独 highlights、cover letter、声明、签署协议、图件等）。该提示是输出层清单，不写入 `desk_decision` 的 `reasons`。

初筛宽严按分区档位（经验值，**仅用于初筛，不用于外审配人**；见 `references/elsevier-workflow.md`）：一区/顶刊最严，三四区明显宽容。Scope 不符是独立拒稿理由；scope 符合不保证送审。**硬性限额（页数、参考文献、摘要、标题、关键词、highlights）一旦超标，任何分区都直接 `Desk Reject`（`hard_limit`），不因“可修复”退回。**

## Stage 1.5 初筛报告与外审确认（强制 gate）

初筛（或跳过初筛）后，先向用户报告，不得自动进入 Stage 2：

- 报告内容：Desk Decision（或 `desk_screening: skipped`）、主因/次因、全部立即拒稿触发点、Scope 结论、学术初筛摘要、产出文件与 Real Submission File Advisory。
- `Desk Reject` / `Return to Author`：报告后结束；不进入 Stage 2。
- `Send for Review`：报告后用交互式提问询问：
  - question：`初筛结果为送审，是否进入审稿人审稿？`
  - options：`进入外审（推荐）` / `暂不送审，只保留初筛报告`
  只有用户选择“进入外审”，才执行 Stage 2。
- 跳过初筛：同样先报告 `desk_screening: skipped` 并询问是否进入 Stage 2。
- 用户未确认时，不得创建 reviewer pool、不得启动审稿子代理、不得生成外审文件。

## Stage 2 分配审稿人（Reviewer Assignment）

**仅在 Stage 1.5 用户确认后执行。**

先读 `references/reviewer-pool.md`。审稿人不是互补画像，而是从同一读者池随机抽取：同 broad field、同 reviewer level、同一 review form、同一套问题。

1. **人数**：非顶刊 `n = max(3, pack.min_reviewers or 3)`；顶刊（L4/L5 或 JIF ≥ 8）`n = max(5, pack.min_reviewers or 5)`；Guide 未核验时非顶刊 3、顶刊 5。顶刊的 5 是**完成报告数**，邀请 8–10 人；非顶刊邀请 4–6 人。决定级冲突追加 R_adj：非顶刊常规上限 5，顶刊常规上限 7；压力测试最多 10，需用户明确要求。
2. **水平**：按期刊 JIF 校准 L1–L5；同一轮所有审稿人同 level。不得用中科院/JCR 分区决定人数或水平；分区只作期刊元数据。
3. **建池**：按 `assets/reviewer-pool-template.json` 生成 `02_assignment/reviewer_pool.json`，8–12 名同领域同 level 候选人（顶刊建议 10–12 名）；只写 broad_field / seniority / review_experience / subfield_familiarity / COI，不写“主要攻击点/语气/严苛度”。
4. **抽取**：随机抽 n 人；做 COI 筛查；记录 `reviewer_count_basis`、`impact_factor`、`impact_factor_status`、`reviewer_level`。
5. **写备忘**：`assignment_en.md/_zh.md` 记录人数依据、JIF 与 level、池抽取、邀请-接受模拟、匿名与保密；标注“经验值/模拟，不是 Elsevier 官方规则”。
6. **禁止**：手挑“一个方法、一个统计、一个应用”；所有人必须评全文，不允许只审一个维度。

## Stage 3 独立外审（Reviews）

**硬性要求：每位审稿人必须由一个 fresh-context 子代理执行。** 用 Qoder `Agent` 工具并行启动 n 个审稿子代理；无法启动子代理时停止，不得降级为同一上下文连续写多份。完整协议、prompt 和 schema 见 `references/reviewer-protocol.md` 与 `assets/reviewer-output.schema.json`。

- 每个子代理只读自己的 packet：manuscript + journal pack + review form + reviewer profile + schema；不读 desk decision、预检、编辑笔记、其他审稿人输出。
- 所有子代理返回前，主 Agent 不写任何 `reviewerN.json`；避免后续审稿人通过文件系统读到。
- 所有审稿人使用 `reviewer-protocol.md` 的同一套 prompt；只有 reviewer_id 和 level_expectation 不同；不写“你是方法/统计/应用专家”。
- 输出 `reviewerN.json`；主 Agent 按 `assets/reviewer-output.schema.json` 检查字段，不合格让该审稿人重做，不得由编辑补写；合格后再生成 `reviewerN_en.md/_zh.md`，中英文结构一一对应。
- 每位审稿人同时输出 `reviewerN_bundle.json`（双语 `summary` / `comments` / `additional_notes`）；主 Agent 校验 `en/zh` 非空后放入 `03_round1/bundles/`，供 Stage 4 决定邮件。`aggregate_reviews.py` 会忽略 `*_bundle.json`，只聚合 `reviewerN.json`。
- 每位审稿人必须：全文阅读（长稿分段并保留页码/章节锚点）、提交 `coverage` 覆盖记录、评估 central claims、写 acceptance case 和 rejection case、每个 major issue 有稳定 `issue_key`、位置/证据/影响/最小修正/severity/confidence，并提交 `countercheck` 最强反证复核、提交前自检。**Major issues 最多 16 条，不是配额：可以少于 16，甚至没有；Minor issues 不进入主报告，写入 `additional_notes`，输出为 `reviewerN_additional_notes_en/zh.md`（中文“额外需要注意”）。**
- 可疑引用可核查 Crossref/OpenAlex/arXiv；无法核实写 `unverified`，不得断言造假；编辑侧另做引用审查。
- 禁止：编造引用/数字/结果、把未核实写成缺陷、引用其他审稿人、预设严苛/宽松、强制三人意见不同。
- 生成后运行 `scripts/aggregate_reviews.py` 做问题级聚合与污染检查（Stage 3.5）。

## Stage 3.5 审稿聚合与冲突追加（Aggregation & Adjudication）

```
python scripts/forensic_audit.py 03_round1/aggregation/forensic_audit.json \
  --out-dir 03_round1/aggregation
python scripts/aggregate_reviews.py 03_round1 --out 03_round1/aggregation \
  --journal "<Stage 0 full name>" --level "<L#>" \
  --audit 03_round1/aggregation/forensic_audit.json
```

审稿报告冻结后，编辑先按 `references/evidence-audit.md` 完成七层取证一致性审计，再运行聚合。聚合器强制校验人数（L1–L3 ≥3，L4–L5 ≥5）、同水平、同期刊、同稿件版本与唯一 reviewer_id；审计的期刊/轮次/版本必须与审稿报告绑定。脚本输出 `review_matrix.json`、`forensic_audit.json`、`forensic_audit_zh.md`、`contradiction_report.json`、`editor_brief_zh.md`。审计发现与审稿人共识分开；阻断性审计设置 `decision_blocked: true` 并返回退出码 3，必须先由编辑处理。编辑按 `reviewer-protocol.md` 处理：

- **事实冲突**（一人说缺失、一人说已有）→ 编辑查原文，不加 R_adj。
- **推荐无明确多数（如 1:1:1）**、**致命缺陷 vs 接受/小修**、**关键问题 1:1** → 从同一池、同一 level 加 R_adj。
- R_adj 只看稿件 + 中立争议问题，不看已有审稿报告；默认同池，专家例外须标注 `editor_requested_expertise`。
- R_adj 返回后写入 `reviewer_adj.json`，重新运行聚合脚本；仍冲突 → 编辑/AC 裁决，不再无限加人；非顶刊常规上限 5，顶刊常规上限 7。
- 不得用平均分或多数票代替证据；`contradiction_report.json` 是编辑决定依据。
- 若污染检查标记措辞高度雷同，不要当作共识；考虑用新采样重跑其中一位审稿人。

## Stage 4 编辑决定邮件（Decision Email）

先读 `03_round1/aggregation/contradiction_report.json`；若 `decision_blocked: true`，先处理阻断性编辑审计发现，不得自动进入决定。按**问题级证据 + 严重度 + confidence** 综合，参考密评；不做平均分或简单多数。一个 fatal 缺陷有强证据时，可压过多数 Accept。

默认档位为 Accept / Minor Revision / Major Revision / Reject and Resubmit / Reject，按以下顺序判定（详见 `references/elsevier-workflow.md`）：

- `Accept`（极罕见）：**所有**审稿人都 Recommend Accept，且没有 major/fatal issue，编辑确认无遗漏。2 份 Accept + 1 份 Minor 仍给 `Minor Revision`，不给 Accept。
- `Minor Revision`：没有 major/fatal 遗留问题；多数为 Minor，且无多数 Reject；修改可在正常小修窗口完成。
- `Major Revision`：存在 major issue，或多数为 Major；需要补实验/重写核心论证，但**编辑/AI 估算全部决定性问题可在 Elsevier 1 个月（30 天）大修窗口内完成**。
- `Reject and Resubmit`：修改方向存在、但**工作量估算超过 1 个月**（需要重跑核心实验、重新收集数据、重做核心主张或重写中心论证）；作者按新稿重新投稿，不保留本轮稿件编号。
- `Reject`：多数为 Reject，或存在强证据的 fatal 缺陷；或研究已无潜力（核心主张无效、伦理/诚信问题、scope 不符）；或即使重投也不值得进入新一轮外审。

**Elsevier 大修窗口按 1 个月计。Stage 4 必须先做 `revision_workload` 评估**：列出必须完成的工作项、估计人日/周、是否 ≤30 天；只有 ≤30 天且有界时才给 `Major Revision`。超过 30 天但仍有潜力 → `Reject and Resubmit`；无潜力 → `Reject`。审稿人推荐是输入，不是票数；编辑改判时必须在总评中说明理由。审稿人意见冲突时，先走 Stage 3.5 的 R_adj/编辑裁决，不要用平均分强行落到某一档。若决定为 `Accept`，流程结束，不进入 Stage 5/6；Stage 7 只做归档总结。

**这份决定邮件就是发给作者的完整审稿意见，不再另生成一封决定信。** 按 `references/output-templates.md` E 的决定邮件形态：

1. 写 `04_decision_r1/decision_email.json`（schema: `assets/review-bundle.schema.json`；模板: `assets/review-bundle-template.json`；审稿人内容来自 `03_round1/bundles/reviewerN_bundle.json`）：
   - `manuscript_id / title / title_zh / journal / author_name / decision`；`decision` 可为 Accept / Minor Revision / Major Revision / Reject and Resubmit / Reject（Elsevier 按 1 个月工作量规则）
   - `editor_summary`：编辑自己的 2–4 句总评，英文 + 中文完全对应；不改写审稿人原话
   - `reviewers[]`：`reviewer_id`、`record_number`（可保留真实记录号的跳号；不填则顺序编号）、可选 `summary`、`comments[]`、可选 `additional_notes[]`；每条 comment/note 必须有 `en` 和 `zh`，内容逐条对应
   - **保留各 Reviewer 分节原文，不按主题合并、不改写、不删条**；密评不写入；minor issues 只放 `additional_notes`，不放进主 `comments`
   - 可选 `associate_editor_metareview`；`include_login_note` / `include_anti_fraud_note` 默认 true
2. 运行：
   `python scripts/render_review_docs.py 04_decision_r1/decision_email.json --decision-out 04_decision_r1 --reviewer-out 03_round1`
   环境缺少 `python-docx` 时加 `--no-docx`，只生成 Markdown，并在交付中注明 Word 未生成。
3. 输出：
   - `04_decision_r1/decision_email_en.md` + `_zh.md` + 同名 `.docx`：完整决定邮件（稿件信息、决定、编辑总评、各 Reviewer 分节、可选 AE 综合意见、防诈骗提示）
   - `03_round1/reviewerN_en.md/_zh.md` + 同名 `.docx`：每位审稿人的独立中英主报告（summary/significance/strengths/major ≤16/questions/recommendation rationale）
   - `03_round1/reviewerN_additional_notes_en/zh.md` + 同名 `.docx`：Minor issues 的“额外需要注意”文件，不进入决定邮件正文
4. 中文稿与英文稿结构、编号、Reviewer 顺序、意见条数完全一致；Reviewer 原话逐条对应，不允许中文版增删。
5. 再审（Stage 6）用同一 renderer，输出到 `06_round2/`；文件名仍为 `decision_email_*`。

## Stage 5 修回（Revision & Response）

产出两份：

1. `plan`：逐条意见 → 拟采取动作 → 修改位置 → 状态（待改/已改/不采纳及理由）。
2. `response`：point-by-point，每条固定三段式：

```
Comment 1.1: "<原意见逐字引用>"
Response: <事实性、礼貌、不空话的回应>
Changes made: Section 3.2, page 7, lines 120-135; new Fig. 4; ...
```

每条必回，不得跳过或合并丢条；密评内容不写入；新增实验要写明新增内容与结果位置。

## Stage 6 再送审（Re-review）

再审同样用 fresh-context 子代理。每位原审稿人只读：自己的上一轮 review + response + revised manuscript，不读其他审稿人报告；替换审稿人从同池同 level 抽，只看 neutral unresolved issues。审稿人给出 `Accept` / `Minor Revision` / `Major Revision` / `Reject`，按 Stage 4 的同一格式生成第 2 轮决定邮件（双语 + Word）：

```
python scripts/render_review_docs.py 06_round2/decision_email.json \
  --decision-out 06_round2 --reviewer-out 06_round2
```

每轮更新 `reviewer_ledger.json`，累计记录与活跃人数分开。默认最多 2 轮，用户可指定更多；再审只核查原意见落实，新致命问题才允许新开意见。

## Stage 7 终审报告（Final Report）

- 轨迹时间线：投稿 → 初筛 → 各轮外审 → 各轮决定
- 每轮关键风险与死穴
- 接收前景定性简评（低/中/高 + 理由），不做"保证接收"结论
- 给作者的可执行清单（按优先级）

## 双语规则（硬性）

- 每个**对外可读阶段报告**都是两份完整文件：`_en.md` 与 `_zh.md`，结构、编号、结论一一对应。
- 内部文件（`reviewerN.json`、`packets/`、`review_matrix.json`、`contradiction_report.json`、`editor_brief_zh.md`、`reviewer_pool.json`、`reviewer_ledger.json`、`decision_email.json`）按机器/内部格式保存，不强制双语。
- 英文稿是正式可交付文本；中文稿是完整对应稿，不是摘要。
- 用户另行要求时，可再生成合并对照版 `_bilingual.md`（左右分节或逐段对照），默认不生成。

## 护栏

- 期刊必须经 Stage 0 锁定；不得用“默认期刊”或“按主题推断”代替用户确认。
- **输入格式不设门槛**：PDF / DOCX / TeX / Markdown / TXT 均可用于模拟；不得因用户上传格式拒稿。**输出必须包含 Real Submission File Advisory**，显式列出真实投稿不接受的格式与真实投稿所需文件；该提示不进入拒稿理由。
- **初筛与审稿人审稿必须分开**：初筛完成先向用户报告；只有 `Send for Review` 且用户明确确认后，才进入 Stage 2；不得在 full 模式下自动送审。
- **硬性限额不分刊级直接拒稿**：页数、参考文献、摘要词数、标题字符、关键词数量、highlights 条数/字符等 Guide 硬限额一旦超高置信超标，`hard_limit` 作主因，Desk Reject；不得降级为 Return to Author。
- 审稿人数按 Guide：非顶刊最少 3 份、顶刊至少 5 份完成报告；审稿人水平按 JIF 校准；期限、初筛松紧仍为经验值，标注"经验值，非 Elsevier 官方规定"。
- 审稿人必须由独立子代理执行；不得在同一上下文连续写三份。
- 允许核心问题自然重叠；不得强制三位审稿人意见不同。
- 不编造具体期刊的官方政策数字；不确定处标注推断依据。
- 审稿人一律匿名编号或虚构身份，不影射真实人物。
- `real` 模式忠实用户提供的意见：不漏条、不改写、不虚构未做的修改。
- 输出是演练与准备材料，不代替真实投稿决策。

## Resources

- `references/journal-matching.md` — 期刊首问、缩写/模糊匹配、多候选消歧、联网核验、记录模板
- `references/journal-editor-setup.md` — 期刊编辑角色、官方 Guide 抓取、pack 状态、抓取失败处理
- `references/desk-screening.md` — 初筛四段式：技术预检、Scope、学术评估、Desk Decision、Journal Pack
- `references/desk-decision-reasons.md` — 桌拒理由库、主因/次因选择、决策 JSON、分析文档结构
- `references/scope-screening.md` — 期刊 Scope 取据、Scope 卡、匹配矩阵、证据标准
- `references/elsevier-workflow.md` — 流程、初筛档位、决定矩阵、期限经验值、信件规范
- `references/reviewer-pool.md` — 同质审稿人池、人数规则、JIF 水平校准、R_adj 与台账
- `references/reviewer-protocol.md` — 独立子代理隔离、reviewer prompt、结构化输出、冲突仲裁
- `references/evidence-audit.md` — 覆盖记录、最强反证复核、冻结后七层编辑取证审计
- `references/output-templates.md` — 各阶段中英模板骨架（含配人备忘、外审报告、聚合简报）
- `assets/journal-packs/_template.json` — 通用期刊 pack 模板（没有默认期刊；含 JIF/min_reviewers 字段）
- `assets/reviewer-output.schema.json` — 审稿人结构化输出 schema（含 coverage / issue_key / countercheck）
- `assets/forensic-audit.schema.json` — 冻结后编辑取证审计 schema
- `assets/forensic-audit-template.json` — 编辑取证审计模板
- `assets/reviewer-pool-template.json` — 审稿人池模板
- `assets/review-bundle.schema.json` — 双语决定邮件/审稿意见 bundle schema
- `assets/desk-decision.schema.json` — Desk Decision JSON schema（含 compliance / additional_triggers / submission_file_advisory）
- `assets/review-bundle-template.json` — 双语 bundle 模板
- `scripts/resolve_journal.py` — 在线期刊解析（Crossref → Elsevier 候选；输出 auto / confirm / select / web / none）
- `scripts/preflight_desk.py` — 技术预检脚本（FAIL/FLAG/INFO/SKIP；不判断 scope/novelty/质量）
- `scripts/forensic_audit.py` — 校验并渲染冻结后编辑取证审计（Markdown + JSON）
- `scripts/aggregate_reviews.py` — 问题级聚合、冲突/R_adj 触发、污染检查、编辑审计纳入
- `scripts/render_review_docs.py` — 渲染完整决定邮件与单人审稿意见（Markdown + Word）
- `scripts/render_desk_decision.py` — 按 `desk_decision.json` 渲染英文信、中文全信、中文分析文档
- `tests/test_resolve_journal.py`、`tests/test_preflight_desk.py`、`tests/test_render_desk_decision.py`、`tests/test_aggregate_reviews.py`、`tests/test_render_review_docs.py`、`tests/test_forensic_audit.py`、`tests/test_evaluation.py` — 回归测试
- `evaluation/run_evaluation.py` — 金标行为评测（召回、误报、证据完整性；`--enforce` 门禁）
