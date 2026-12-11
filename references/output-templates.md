# 各阶段中英模板骨架

> 用法：骨架只规定结构与必需字段，正文由模拟内容填充。每份 `_en.md` 与 `_zh.md` 结构、编号、结论必须一一对应；中文版是完整对应稿，不是摘要。初筛信件与桌拒分析可由 `scripts/render_desk_decision.py` 按 `01_desk/desk_decision.json` 渲染；本文件保留模板规范。
>
> 所有模板中的 `<journal>` 一律使用 Stage 0 锁定的期刊全名；不得套用任何示例刊、其他 run 或其他期刊。
> 编辑总评与审稿意见必须遵循 `review-style.md`：直接、具体、反防御性、无 AI 腔；风格 pass 不得改变证据、严重度或决定。

## A. 初筛备忘 Desk Screening Memo

EN:

```markdown
# Desk Screening Memorandum (Simulated)

Manuscript ID: <SIM-YYYY-XXXX> | Date: <YYYY-MM-DD>
Target journal: <journal> | Tier: <CAS zone / JCR> | Type: <article type>
Review model: <single-blind / double-blind>

## Input Files
- Manuscript: <...>
- Abstract: <separate / in manuscript / missing>
- Highlights: <provided (n) / missing>
- Cover letter: <provided / missing>
- Title page / author info: <...>
- Figures/tables: <separate / in manuscript / missing>
- Supplementary: <provided / none>
- Declarations: <...>

## Technical Preflight
- Report: `01_desk/preflight_zh.md` (FAIL <n> / FLAG <n> / SKIP <n>)
- Blockers: <...>
- Fixable / return-to-author items: <...>
- Manual checks completed: <...>

## Journal Scope Profile
- Sources: <Aims & scope URL> (accessed <YYYY-MM-DD>); <Guide for Authors URL>
- Covered topics: <...>
- Article types: <...>
- Boundaries / exclusions: <...>
- Recent article signals: <3–5 titles>

## Recent Publication Check
| Keyword | Window | Journal site query | Matches (title/date/DOI) | Verdict |
|---|---|---|---|---|
| ... | <YYYY-MM-DD..YYYY-MM-DD> | <URL> | <title, date, DOI> | similar found / none |

## Scope Fit Matrix
| Manuscript element | Evidence (Sec/Fig/Page) | Scope requirement / quote | Source | Verdict |
|---|---|---|---|---|
| ... | ... | ... | ... | match/adjacent/mismatch |

## Scope Conclusion
<In scope / Adjacent / Out of scope + key evidence>

## Academic Assessment
### Novelty
- C1: closest prior work <DOI/URL, date>; delta <...>; verdict <novel/incremental/insufficient/unverified>; confidence <...>
### Completeness
### Method & Claims
### Significance & Readership
### Clarity & Contribution
### Article Type & Ethics

## Decision
<Desk Reject | Return to Author | Send for Review>

## Decision Ledger
| Reason category | Evidence (Sec/Fig/Page + quote) | Source (journal URL) | Confidence | Decision |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |

## Rationale
<3-6 sentences, evidence-anchored>
## Notes for Next Stage
```

ZH：标题改为《编辑初筛备忘（模拟）》，其余小节逐项对应翻译；Recent Publication Check 表头对应：检索词 / 时间窗口 / 期刊站查询 / 匹配文章 / 判定；Scope 表头对应：稿件要素 / 稿件证据 / scope 要求或原文 / 来源 / 判定；Decision Ledger 表头对应：理由类别 / 稿件证据 / 期刊来源 / 置信度 / 决定。

## A2. 初筛完成报告与外审确认（强制 gate）

初筛完成后、进入 Stage 2 前，用以下结构向用户报告并等待确认：

```markdown
# 初筛完成报告

- 期刊：<journal full name>
- 稿件：<title>（<manuscript_id>）
- Desk Decision：<Desk Reject | Return to Author | Send for Review>
- 主因：<label_zh>（<code>）
- 次因：<label_zh>（<code>） / 无
- Scope：<in-scope | adjacent | out-of-scope>
- 学术初筛：<novelty / completeness / method / significance 摘要>

## 全部立即拒稿触发点
<逐条列类别、证据、位置、来源>

## 产出
<deliverables/初筛/editor_decision.md 与 editor_decision.docx>

## 下一步
- Return to Author：流程结束，不进入外审。
- Desk Reject：**必须询问用户**“初筛结果为 Desk Reject，是否仍要进入审稿人审稿？”
  - 结束，只保留初筛报告（推荐）→ 流程结束。
  - 覆盖初筛结论，继续外审 → 在 `00_intake.md` 记录 `desk_reject_overridden: true`、`override_reason`、`overridden_at`，保留原初筛结论后执行 Stage 2。
- Send for Review：**询问用户**“初筛结果为送审，是否进入审稿人审稿？”
  - 进入外审 → 执行 Stage 2。
  - 暂不送审 → 保留初筛报告，结束。
```

不得在用户确认前创建 reviewer pool 或启动审稿子代理。

## B0. 退回作者信 Return to Author

EN:

```markdown
Dear <Author Name>,

Thank you for submitting your manuscript "<title>" (Ref: <manuscript_id>) to <journal>.

We have completed the initial assessment and are returning your manuscript before external
review so that you can <correct the formatting / provide the missing materials>.
Missing declarations or optional files alone must not trigger this return. No external
review has been undertaken at this stage.

Please address the following items and resubmit when ready:
1. <required fix>
2. <required fix>

Sincerely,
Handling Editor (simulated)
<journal>
```

ZH：完整中文信，称呼、退回原因、逐项修改要求一一对应。

## B. 桌拒邮件 Desk Reject Email（sample-derived）

以下骨架来自用户提供的 Elsevier novelty 桌拒样例。只替换变量，不改变语气和结构。

填充规则：

- `<journal>`：Stage 0 锁定的期刊全名；不要写死任何示例刊或历史 run。
- `<manuscript_id>`：模拟用 `SIM-YYYY-XXXX`；`real` 模式用原编号。
- `<author>`：从 title page / cover letter 取姓名；不要根据姓名猜性别或称谓；不确定用 `Dear <Author Name>,`。
- `<REASON_PARAGRAPH>`：主因 1 段 + 次因最多 2 段，按 Decision Ledger 顺序拼接；完整理由库见 `references/desk-decision-reasons.md`。其余已核实的立即拒稿触发点由 `additional_triggers` 在理由段后逐条列出，不得省略。
- **Real Submission File Advisory**：把 `submission_file_advisory` 完整合并进唯一的编辑决定信；写明哪些输入格式不能用于真实投稿、真实投稿需要哪些文件。该提示不进入 `reasons`，不再单独生成文件。
- 编辑署名：`Handling Editor (simulated)`；不要复制样例中的真实编辑姓名。
- Elsevier 标准页脚（FAQ/客服/防诈骗）可按需附上；技能默认不复制，以免冗长。

EN:

```markdown
Ref.: Ms. No. <manuscript_id>
<title>
<journal>

Dear <Author Name>,

Thank you for submitting your manuscript to <journal>. I regret to inform you that your
manuscript does not reach the required quality standard of this journal and we must therefore
reject it. Please refer to the comments listed at the end of this letter for details of why I
reached this decision.

We appreciate your submitting your manuscript to this journal and for giving us the
opportunity to consider your work.

Kind regards,

Handling Editor (simulated)
Editor
<journal>

Comments:

Thank you for sending your above paper for possible publication in <journal>. Although it was
felt that your research was quite interesting, we are publishing only the most highly rated
papers for publication in <journal> in order to maintain our high rankings and impact factor.
Those papers that aren't selected typically could improve in a number of areas such as a more
thorough discussion of the design, development, testing and evaluation results; clarifying the
key significance of the research contribution; making sure the references are the most recent
in your paper's research field of relevance; ascertaining that the research fits the aims and
scope of the journal; and a better command and flow of English writing throughout the paper.

<REASON_PARAGRAPH>

We appreciate you submitting your manuscript to <journal> and thank you for giving us the
opportunity to consider your work.
```

理由段变体（只选一段替换 `<REASON_PARAGRAPH>`）：

- **Novelty（样例原文）**：Although your manuscript falls within the aim and scope of this journal, it is being declined due to lack of sufficient novelty. We receive a much larger number of papers than we are able to accept.
- **Scope**：Although the research may be of interest, the manuscript does not fall within the aims and scope of <journal>, which focuses on <scope summary>. We therefore cannot consider it for publication in this journal.
- **Quality / completeness**：Although your manuscript falls within the aim and scope of this journal, it does not reach the required quality standard because <specific evidence from the Decision Ledger: incomplete study / insufficient validation / unclear contribution>. We receive a much larger number of papers than we are able to accept.
- **Compliance（已核实身份/贡献矛盾或投稿诚信问题）**：The submission raises unresolved compliance or integrity concerns: <specific, verified inconsistency from the Decision Ledger, including the material location>. Missing declarations or optional files alone must not be used here.
- **Hard limit（硬性限额超标）**：The manuscript exceeds a mandatory journal limit: <pages / references / abstract words / title characters / keywords / highlights, with exact numbers and the Guide limit>.
- **Ethics（作者身份/贡献不一致）**：The manuscript also raises unresolved ethical or integrity concerns: <specific, verified inconsistency; use neutral factual wording>.
- **English**：Although the research may be of interest, the level of English throughout the manuscript does not meet the journal's required standard for peer review.
- **Other**：Although your manuscript was carefully considered, it does not meet the journal's current requirements for publication. <specific reason>.

次因规则：`scope` 用 “borderline fit”，`novelty` 用 “incremental”，避免与主因的 “falls within scope” 矛盾；完整规则见 `desk-decision-reasons.md`。

ZH：完整中文信，逐段对应；`<journal>` 同样用 Stage 0 锁定的期刊名；理由段按 Decision Ledger 主因替换；不要复制样例中的真实编辑姓名。

## B2. 送审通知 / Under Review 邮件 Send-for-Review Notification（sample-derived）

以下骨架来自用户提供的 Elsevier “currently under review” 通知。

填充规则：

- `<journal>`：Stage 0 锁定的期刊全名；`<manuscript_id>`：模拟用 `SIM-YYYY-XXXX`，`real` 模式用原编号；`<title>`：稿件标题；`<author>`：通讯作者姓名（从 title page / cover letter 取，不猜称谓）。
- `<tracking_url>`：模拟邮件用占位或省略；**不要复制样例中的真实 UUID、WeChat signature 或 tracking 链接**。
- 签名：`Journal Office of <journal> (simulated)`；不要复制样例中的真实编辑部签名。
- 若目标期刊没有 tracking 页面：删掉 tracking 两段，改用下面的 fallback 句。
- 微信通知段：仅当目标期刊确实提供时添加，用 `<WeChat instructions>` 占位，不复制样例中的真实签名链接。

EN:

```markdown
Manuscript Number: <manuscript_id>
Manuscript Title: <title>
Journal: <journal>

Dear <Author Name>,

Your submitted manuscript is currently under review. You can track the status of your
submission in Editorial Manager, or track the review status in more detail using
Track your submission here:
<tracking_url>

This page will remain active until the peer review process for your submission is
completed. You can visit the page whenever you like to check the progress of your
submission. The page does not require a login, so you can also share the link with your
co-authors.

We hope you find this service useful.

Kind regards,
Journal Office of <journal> (simulated)
```

无 tracking 链接时的 fallback：

> Your submitted manuscript has been sent for external review. You can track its status in Editorial Manager. No action is required from you at this stage. We will contact you when the review process is complete.

ZH：完整中文信，抬头（稿件编号/标题/期刊）与正文逐段对应；不包含审稿人信息；不复用样例中的真实 tracking UUID / 微信签名链接。

## B3. 桌拒分析文档 Desk Reject Analysis（仅中文）

仅在 `Desk Reject` 时生成；与决定信理由段一一对应（R1 = 主因，R2/R3 = 次因），并增加“全部立即拒稿触发点”一节，合并主因、次因与 `additional_triggers`。用完整中文句子，不只列关键词。

```markdown
# 桌拒分析报告

- 稿件编号：<manuscript_id>
- 稿件标题：<title>
- 目标期刊：<journal>
- 决定：Desk Reject
- 主因：<label_zh>（<code>）
- 次因：<label_zh> / 无
- 主因置信度：<high/medium/low>

## 一、结论摘要
<说明主因、次因、总体判断>

## 二、初筛依据
### 技术预检
<preflight 摘要>
### Scope 核验
<scope 结论与摘要>
### 学术初筛
<novelty / completeness / method / significance 摘要>

## 三、桌拒原因逐条分析
### R1. <label_zh>（<code>，主因）
**编辑看到的证据：** <evidence>
- 位置：<where>
- 来源：<source>
- 置信度：<confidence>
**为什么构成桌拒：** <完整分析>
**对应决定信：** Comments 第 2 段（主因）。
**修改建议：**
1. <具体建议>
2. <具体建议>

### R2. <label_zh>（<code>，次因）
<同上结构>

## 四、全部立即拒稿触发点
<合并主因、次因与 additional_triggers，逐条列类别、证据、位置、来源、修改建议；不得省略>

## 五、修改优先级
<先主因后次因，再附加触发点，给出可执行顺序>

## 六、重投/改投建议
<scope 问题优先改投；novelty 先补对比；compliance/格式先修再投>

## 七、真实投稿文件提示
<可接受的审阅输入格式；真实投稿不接受的格式；真实投稿必需文件；不作为拒稿理由>

## 八、仍需人工确认
<不确定项；没有则写“无”>
```

## C. 配人备忘 Assignment Memorandum（内部）

EN:

```markdown
# Reviewer Assignment Memorandum (Simulated, Editorial Internal)

Manuscript ID: <SIM-YYYY-XXXX> | Round: 1
Target journal: <full name> | Review model: <...>
JIF: <value or "unverified"> | Reviewer level: <L1-L5>

## Reviewer Count
<n> reviewer(s): non-top minimum 3 / top-tier at least 5; based on <Guide minimum / user override>.
(Simulation heuristic, not an official Elsevier rule.)

## Pool Calibration
| Item | Value |
|---|---|
| JIF | <...> |
| JIF status | verified / unverified |
| Reviewer level | L1-L5 |
| Pool size | <n> |
| Count basis | <...> |

## Selected Reviewers
| Reviewer | Level | Broad field | Subfield familiarity | COI |
|---|---|---|---|---|
| Reviewer 1 | L3 | <...> | <...> | none |

All reviewers use the same review form and assess the whole manuscript.
No complementary role assignment.

## Invitation Simulation
<accepted / declined-replaced, one line each>

## Confidentiality Notes
<anonymity requirements, conflict-of-interest screening>
```

ZH：同结构中文版，表格列名对应。

## D. 外审报告 Reviewer Report

EN:

```markdown
# Reviewer <n> Report (Simulated)

Manuscript ID: <SIM-YYYY-XXXX>
Reviewer level: <L1-L5>
Reviewer confidence (1-5): <n>
Recommendation: <Accept | Minor Revision | Major Revision | Reject and Resubmit | Reject>

## Summary
<2-4 sentences in the reviewer's own voice; no critique>

## Central Claims and Evidence
| Claim | Support | Evidence |
|---|---|---|
| <C1> | supported / partial / unsupported / unverifiable | <section/table/figure> |

## Significance and Novelty
<...>

## Coverage
- Whole paper read: <yes/no>
- Sections read: <...>
- Access limitations: <...>

## Strengths
1. <claim + evidence>
2. ...

## Major Issues
### M1. <short title>
- Issue key: <stable-key>
- Type: <incorrect_result | proof_gap | missing_specification | unclear_exposition | inapplicable | unconfirmed_suspicion | style>
- Severity / confidence: <fatal|major|minor> / <1-5>
- Location: <section/page/figure/table/equation/quote>
- Context and assumptions: <...>
- Evidence: <...>
- Discovery trace: <method; materials checked; observation; conclusion>
- Strongest counterevidence: <...>
- Countercheck result: <confirmed | narrowed>
- Affected claims: <...>
- Requested action: <smallest sufficient correction>

## Additional Notes (merged into this report)
1. <minor comment + brief discovery trace>

## Questions to Authors
1. <answerable question>

## Reasons for Acceptance
1. <strongest case; up to 4>

## Reasons for Rejection
1. <strongest case; up to 4; each with at least 2 supporting bullets>
   - <support>
   - <support>

## Missing or Unverifiable Evidence
<...>

## Reproducibility, Ethics, and Scope
<...>

## Recommendation
<...>

## Confidential Comments to the Editor
<not included in any author-facing document>

## Self-check
- all major issues located: yes/no
- all central claims assessed: yes/no
- acceptance and rejection cases included: yes/no
- no unverified citations claimed: yes/no
- no other reviews seen: yes/no
```

ZH：完整中文版；所有字段、编号、严重度、confidence 与英文版一一对应。`Confidential Comments` 同样完整翻译，但只存档，不得进入 response letter。

## D2. 审稿聚合与冲突报告（内部）

```markdown
# 审稿聚合与冲突报告（内部）

- 期刊：<...>
- 轮次：<...>
- 审稿人水平：<L#>
- 审稿人：R1 <recommendation/confidence>；R2 ...；R3 ...

## 推荐分布
<Accept × n；Minor × n；Major × n；...>

## 核心问题矩阵
| Cluster | Dimension | Severity | Reviewers | Claim |
|---|---|---|---|---|
| C1 | statistics | fatal/major/minor | R1, R2 | <short> |

## 冲突与处理
| Type | Reviewers | Action | Reason |
|---|---|---|---|
| recommendation_conflict | R1, R2, R3 | add_adjudicator | <...> |
| possible_factual_conflict | R1, R2 | editor_resolve | <...> |

## R_adj 建议问题
1. <neutral question; no reviewer positions>

## 污染检查
<flags or "none">

## 编辑取证审计
- 是否纳入：<yes/no>
- 阻断发现：<yes/no>
- <AUD-ID | layer | status | location | impact；与审稿人共识分开>

## 编辑提示
- 不以平均分/多数票代替证据。
- fatal 强证据可压过多数 Accept。
- 决定邮件保留各 Reviewer 分节原文，不按主题合并改写；内部保留 dissent。
```

## E. 决定邮件 Decision Email

> 输入是 `04_decision_r1/decision_email.json`（结构化 bundle，见 `assets/review-bundle-template.json`）。由 `scripts/render_review_docs.py` 在 `deliverables/独立审稿/md格式` 与 `word格式` 中生成 Markdown + Word。**保留各 Reviewer 分节原文，不合并、不改写、不删条；密评不写入。**

EN:

```markdown
# Review Decision (Simulated) - Round <n>

Manuscript Number: <SIM-YYYY-XXXX>
Manuscript Title: <title>
Journal: <journal full name>

Dear <Author>,

<decision paragraph: Major Revision / Minor Revision / Reject；Accept 仅在全部审稿人 Accept 且无 major/fatal 时使用；Elsevier 大修窗口按 1 个月计：AI/编辑估算 ≤30 天且有界 -> Major Revision；>30 天但仍有潜力 -> Reject and Resubmit；无潜力/fatal -> Reject>

I enclose the reviewers' comments for your reference.

<optional login note>

Sincerely,
Handling Editor (simulated)
<journal full name>

Reviewers' comments:

<editor summary, 2-4 sentences>

## Reviewer #1
<optional reviewer summary>

1. <verbatim reviewer comment>
2. ...

## Reviewer #2
...

## Reviewer #3
...

## Associate Editor Metareview (optional)
<...>

<optional anti-fraud note>
```

ZH：完整中文版；稿件信息、决定、编辑总评、Reviewer 编号、每节意见条数与英文版一一对应。Reviewer 原话逐条翻译，不增删、不合并。`record_number` 可保留真实记录号的跳号；不填则顺序编号。

**主报告最多 16 条 major（不是配额，可以少于 16，甚至没有）；minor issues 不进入决定邮件**，但会并入每位审稿人的独立报告。

每位审稿人只生成一份报告，合并 major/minor 意见，并为每条意见展示“发现来源”：

```
deliverables/独立审稿/md格式/reviewer_1.md
deliverables/独立审稿/word格式/reviewer_1.docx
deliverables/独立审稿/md格式/reviewer_2.md
deliverables/独立审稿/word格式/reviewer_2.docx
...
```

## F. 修订计划 Revision Plan

EN:

```markdown
# Revision Plan (Simulated)

Manuscript ID: <SIM-YYYY-XXXX> | Round: <n>

| ID | Comment (short) | Action | Location | Status |
|---|---|---|---|---|
| 1.1 | <short> | <add experiment / rewrite / clarify> | <Sec/Fig/Page> | Pending |
```

ZH：列名改为 编号 / 意见摘要 / 拟采取动作 / 修改位置 / 状态。

## G. Response Letter

EN:

```markdown
# Response to Reviewers (Simulated)

Manuscript ID: <SIM-YYYY-XXXX> | Title: <title>

Dear Editor and Reviewers,

We thank you for the constructive comments. We have revised the manuscript accordingly.
Below we respond to each comment point-by-point. Changes are marked in the revised
manuscript and summarized here.

## Reviewer 1

### Comment 1.1
> <verbatim comment>

**Response:** <factual, courteous, specific>

**Changes made:** <Section, page, lines; new figures/tables; new results>

### Comment 1.2
...

## Reviewer 2
...

Sincerely,
The Authors
```

ZH：完整中文版；引用意见保留原文（英文），回应与修改说明用中文完整表述；编号一致。

## H. 再审报告 Re-review Report

EN:

```markdown
# Re-review Report (Simulated) - Round 2

Manuscript ID: <SIM-YYYY-XXXX>
Reviewer <n> | Original reviewer: <yes/no> | Confidence: <1-5>
Recommendation: <Accept | Minor Revision | Major Revision | Reject>

## Verification of Previous Comments
| Comment | Addressed? | Evidence |
|---|---|---|
| 1.1 | Yes/Partially/No | <where/how> |

## New Concerns (only if critical)
<...>

## Confidential Comments to the Editor
<...>
```

ZH：同结构中文版。

## I. 终审报告 Final Report

EN:

```markdown
# Final Review Simulation Report

Manuscript ID: <SIM-YYYY-XXXX> | Target journal: <...> | Tier: <...>

## Timeline
| Stage | Date (simulated) | Outcome |
|---|---|---|

## Key Risks by Round
## Acceptance Outlook
<Low / Medium / High + reasons; no guarantee>
## Prioritized Action List
1. <highest-impact fix>
```

ZH：完整中文版，结论与优先级一致。
