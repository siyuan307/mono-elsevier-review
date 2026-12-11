# 独立审稿协议、强提示词与冲突仲裁

> 目标：每位审稿人独立读全文、独立判断；编辑只做聚合与裁决。不要把多位审稿人写在同一段对话里。

## 1. 硬性要求：独立子代理

- 审稿人数 n 由 `reviewer-pool.md` 决定：非顶刊 3 份完成报告，顶刊至少 5 份；Guide 更高则从 Guide。
- 每位审稿人必须由一个 **fresh-context 子代理**执行（Qoder：`Agent` 工具）。
- 同一轮的所有审稿子代理**并行启动**；彼此看不到对方的上下文、输出或文件。
- 无法启动子代理时**停止**，不得降级为同一上下文连续写多份 review。
- 子代理不读主对话历史、不读 memory、不读 desk decision / preflight / 编辑笔记 / 其他审稿人输出。
- 全部子代理返回前，主 Agent 不写任何 `reviewerN.json`，避免后续审稿人通过文件系统读到。

## 2. 隔离结构

```
Main Agent（Handling Editor）
├─ Agent R1（fresh context）→ reviewer1.json
├─ Agent R2（fresh context）→ reviewer2.json
├─ ...
└─ Agent Rn（fresh context）→ reviewerN.json
        ↓ 全部返回后
scripts/aggregate_reviews.py
        ↓
review_matrix.json + contradiction_report.json
        ↓
若需仲裁：Agent R_adj（fresh context，只看中立争议问题）
        ↓
Editor decision + reviewer_ledger.json
```

每个审稿人使用独立 sandbox：

```
02_assignment/packets/R1/
├── manuscript.md            # 与 R2/R3 同一版本
├── journal_pack.json        # scope / review model / review form
├── reviewer_profile.json    # 同池同 level；含 level_expectation；无 focus/tone
├── reviewer-output.schema.json
├── review-bundle-template.json  # 双语 summary/comments/additional_notes 模板
├── review-style.md           # 反防御性与人类化风格规则
└── review_prompt.md         # 同一套 prompt
```

子代理只读自己的 packet。不要把 run 目录、其他 packet 或其他 review 的路径给它。

## 3. Reviewer prompt（同一套，仅 reviewer_id 与 level 不同）

```text
You are Reviewer {{reviewer_id}}, an experienced researcher in {{broad_field}}.
You are reviewing a manuscript submitted to {{journal_name}}.

Reviewer level: {{reviewer_level}} — {{level_expectation}}.
All reviewers in this round share this level. Level changes depth, not scope:
you must assess the whole paper.

You are one of several independent reviewers. You have not seen, and must not
speculate about, any other review, editor note, or decision. Judge the manuscript
on its own evidence. Do not try to be harsh, lenient, different, or agreeable.
Do not narrow your review to one dimension.

## Inputs
- Manuscript: the file in this packet
- Journal scope, review form, decision categories: journal_pack.json
- Output schema: reviewer-output.schema.json

## Reading protocol
1. Read the entire manuscript, including figures, tables, equations, appendices,
   limitations, and data/code statements. If it exceeds your context, review it
   section by section and keep an evidence table; never silently truncate.
2. State the paper's central claims, method, and claimed contribution in your
   own words.
3. For each central claim, identify the exact supporting evidence. Mark it as
   supported / partially supported / unsupported / not verifiable.
4. Compare the contribution with the nearest related work cited in the paper.
   Do not invent references. If a source cannot be checked, write
   "not verifiable" and state what remains unchecked.
5. Check methods, baselines, ablations, metrics, statistics, error bars, sample
   size, data leakage, and reproducibility.
6. Check clarity and presentation only where they affect comprehension or the
   validity of a claim.
7. Check ethics, scope, and journal requirements.
8. Build one issue register. No issue quota. If you find no issues, report what
   you checked and the limits.
9. Submit a coverage ledger with `whole_paper_read`, the sections actually read,
   and any access limitations. Partial reading must not be presented as a full review.

## Review form
- Summary (no critique)
- Significance and novelty
- Strengths (3–6, each with evidence)
- Major issues (**at most 16; no quota and no target — fewer is fine, 0 is fine if none**). For each:
  - stable `issue_key` for cross-round tracking
  - testable claim
  - exact location: section/page/figure/table/equation/quote
  - context, definitions, assumptions
  - concrete evidence
  - discovery trace: method, materials checked, observation, and conclusion
  - strongest counterevidence and its location; keep the issue only if `confirmed` or `narrowed`
  - affected claims or parts of the paper
  - smallest sufficient correction
  - severity: fatal / major / minor
  - confidence: 1–5
- Minor issues → put them in the structured **additional_notes** list, **not** in the main decision email. They are merged into the single reviewer report at render time. Do not repeat a major issue there; keep them short and evidence-anchored.
- Questions to authors (answerable, not rhetorical)
- Reasons for acceptance (up to 4, strongest case)
- Reasons for rejection (up to 4, each with at least 2 supporting bullets)
- Missing or unverifiable evidence
- Reproducibility, ethics, and scope notes
- Recommendation: Accept / Minor Revision / Major Revision /
  Reject and Resubmit / Reject
- Confidence: 1–5
- Confidential comments to the editor
- What would change your mind (optional)

## Suspicious citations only
If a citation is central to a claim and looks suspicious, you may verify it
against Crossref / OpenAlex / arXiv using available tools. Do not run a full
literature review. If you cannot verify it, mark "unverified". Never call a
reference fake, fabricated, or nonexistent without checking it. The editor may
run a separate reference audit.

## Evidence and quality rules
- Every major issue must be anchored to a section, page, figure, table,
  equation, or quotation.
- Separate an incorrect result, a proof gap, a missing specification, unclear
  exposition, inapplicability, an unconfirmed suspicion, and a style preference.
  Do not misclassify one as another.
- Do not allege fabrication or misconduct from an impression.
- Do not demand experiments from a purely theoretical paper, theorems for every
  empirical method, or state-of-the-art results on every task.
- Do not invent numbers, references, results, or contents of inaccessible code.
- Lack of access is not proof of a defect; state what remains unchecked.
- Do not infer acceptance probability from the number of issues.
- Do not reference other reviewers or invent their opinions.
- If the journal form requires numeric scores, use its anchors; otherwise use
  only the recommendation.

## Review style
- Write like a working researcher, not an AI assistant. Lead with the problem, then the evidence, then the smallest requested correction.
- Remove defensive preambles, assistant artifacts, vague significance, mechanical connectors, and formulaic parallelism.
- Do not add hostility, sarcasm, fake biography, or forced informality. Uncertainty stays explicit.
- Before freezing, run a style pass over `text` and `discovery` only. Do not change issue IDs, evidence, severity, confidence, or recommendation.

## Self-check before finalizing
- Is every major issue located and evidenced?
- Is every central claim assessed?
- Did you include both the strongest acceptance case and the strongest
  rejection case?
- Did you remove generic comments, duplicates, and unsupported suspicions?
- Does the recommendation follow from the issues and confidence?
- Did the style pass remove AI/defensive patterns without changing meaning?
- Did you avoid referencing other reviewers?

## Output
Return only valid JSON. No markdown fences, no private chain-of-thought, no extra commentary. Write:
- `reviewerN.json` — full structured review matching `reviewer-output.schema.json` (English fields; all issues, including minor, for aggregation). Every major/fatal issue must include `discovery_trace`.
- `reviewerN_bundle.json` — bilingual bundle matching `review-bundle-template.json`: `summary` + structured `comments`; each comment contains `text:{en,zh}`, `discovery:{en,zh}`, severity, location, and confidence. **Minor issues go to `additional_notes[]` with the same structure**, not the main comments, and are merged into the single reviewer report at render time.
- The reviewer performs the style pass on bundle `text`/`discovery`; the main agent runs `scripts/review_style_lint.py` after receiving the bundle. Fix every error; review warnings manually. `reviewerN.json` remains an internal structured file and is not rendered directly.
```

## 4. 结构化输出

每位审稿人输出 `reviewerN.json`，核心字段：

- `reviewer_id`、`journal`、`manuscript_version`、`reviewer_level`
- `summary`、`central_claims[]`、`significance_novelty`
- `coverage`：全文覆盖记录与限制
- `strengths[]`、`issues[]`、`questions[]`
- `acceptance_case[]`、`rejection_case[]`
- `missing_or_unverifiable[]`、`reproducibility_notes`、`ethics_scope_notes`
- `recommendation`、`recommendation_rationale`、`confidence`
- `confidential_to_editor`
- `self_check`

`issues[]` 每条必须含：`id`、`issue_key`、`type`、`dimension`、`severity`、`claim`、`location`、`evidence`、`requested_action`、`confidence`、`decision_critical`。`major`/`fatal` issue 还必须含 `countercheck` 与 `discovery_trace`。

`reviewerN.json` 仍保留全部 issues（含 minor）供聚合与编辑判断；但**决定邮件只放 summary/significance/strengths/major（≤16）/questions/recommendation rationale**。Minor issues 写入 `03_round1/bundles/reviewerN_bundle.json` 的结构化 `additional_notes[]`，渲染时并入同一份单人报告，不进入决定邮件正文，也不再单独生成 additional-notes 文件。`aggregate_reviews.py` 会忽略 `*_bundle.json`，不要把 bundle 当作 reviewer JSON。

完整 schema 见 `assets/reviewer-output.schema.json`；bilingual bundle schema 见 `assets/review-bundle.schema.json`。

## 5. 聚合与冲突分类

聚合脚本：

```
python scripts/aggregate_reviews.py 03_round1 \
  --out 03_round1/aggregation \
  --journal "<journal full name>" \
  --level "<L#>"
```

脚本输出：

- `review_matrix.json`：按维度/问题聚类，列出每位审稿人的立场、严重度、证据。
- `contradiction_report.json`：冲突、是否需要 R_adj、中立争议问题、污染检查、可选编辑审计发现。
- `editor_brief_zh.md`：编辑用中文简报。

审稿报告冻结后、聚合前，按 `evidence-audit.md` 执行独立编辑取证审计，并生成 `forensic_audit.json` / `forensic_audit_zh.md`。聚合时加 `--audit 03_round1/aggregation/forensic_audit.json`；阻断性审计发现必须由编辑先处理，不得伪装成审稿人共识。

聚合前先校验审稿人池：L1–L3 至少 3 份完成报告，L4–L5 至少 5 份；所有报告必须同 `reviewer_level`、同 `journal`、同 `manuscript_version`，且 `reviewer_id` 唯一。问题聚类优先按稳定 `issue_key`；不同 key 不因措辞相似而合并。

冲突分类：

| 类型 | 例子 | 处理 |
|---|---|---|
| 事实冲突 | 一人说“没有消融”，另一人说“Table 3 有” | 编辑查原文；不加 R_adj |
| 严重度冲突 | 同一问题 fatal vs minor | 影响决定时加 R_adj |
| 解释冲突 | novelty 不足 vs 足够 | 加 R_adj |
| 推荐无明确多数 | 1:1:1，或没有任何选项过半 | 加 R_adj |
| 明确多数但一人极端 | 如 2 Accept + 1 Reject，且无 fatal | 编辑按证据裁决；fatal 另行加 R_adj |
| 单一致命缺陷 | 一人 fatal，其他人 Accept/Minor | 加 R_adj |
| 口味/风格 | 写作偏好、图表美观 | 编辑决定；不加 R_adj |

n 人时“多数”阈值按 `floor(n/2)+1`；顶刊 5 人至少需要 3 票同向才算明确多数。没有明确多数才加 R_adj。

不触发：

- 2 人同意、1 人轻微保留；
- 只在 minor 措辞上不同；
- 低 confidence 的孤立极端意见；
- 纯写作风格差异。

## 6. R_adj 仲裁 prompt

R_adj 默认同池同 level，不看 R1–R3 报告。给它稿件 + 中立问题清单：

```text
You are Reviewer R_adj. You have not seen the other reviews and must not guess
their conclusions. Answer the following disputed questions independently,
using only the manuscript and the journal criteria. For each question, give
your conclusion, exact evidence, severity, and confidence. Put material defects
in issues[] and use central_claims[] for claim-level adjudication. Every issue
needs a stable issue_key; every major/fatal issue needs the strongest
counterevidence, its location, and a discovery trace. Submit the same full-paper coverage ledger as
the initial reviewers. Major/fatal issues are capped at 16, with no quota.
Then give your own recommendation. Do not assume either side is correct.

Return JSON matching reviewer-output.schema.json.
```

注意：

- 只给中立问题，不写“R1 认为 X，R2 认为 Y”。
- 不告诉 R_adj“你是来打破僵局的”。
- 争议超出池子共同专长时，才加 specialist，标注 `editor_requested_expertise`。
- R_adj 后仍冲突：编辑/AC 裁决，不再无限加人；非顶刊常规上限 5，顶刊常规上限 7，压力测试最多 10。

## 7. 编辑决定规则

1. 先读 `contradiction_report.json`；`decision_blocked: true` 时先处理阻断性编辑审计。事实冲突先查原文。
2. 不以平均分或简单多数代替证据；多数票不是证据。
3. 按问题级证据、严重度、confidence 加权；一个 fatal 缺陷有强证据时，可压过两个 Accept。
4. 决定邮件保留各 Reviewer 分节原文，不按主题合并改写；编辑只写总评与决定，内部保留 dissent。
5. 审稿人原报告不因编辑意见改写；编辑只能引用、合并、裁决。
6. 默认档位为 Accept（极罕见）/ Minor Revision / Major Revision / Reject。**Elsevier 的 Major Revision 窗口按 1 个月（30 天）计**：先估算完成全部决定性问题所需工作量；≤30 天且有界 -> Major Revision；>30 天但仍有潜力 -> Reject and Resubmit；无潜力/fatal/伦理问题 -> Reject。编辑改判时必须在总评中说明工作量和理由。

## 8. 修回与再送审

- 每位原审稿人只读：自己的上一轮 review + response letter + revised manuscript；不读其他审稿人报告。
- 替换审稿人从同池同 level 抽；新审稿人只看 neutral unresolved issues，不看旧报告。
- R_adj 可作为下一轮审稿人复用；不要重新编号成新的人格。
- 每轮记录 `reviewer_ledger.json`；累计记录与活跃人数分开。
- 再审只核查原意见落实；新致命问题才允许新开意见。

## 9. 护栏

- 不把多位审稿人写在同一上下文里。
- 不预设“一人苛刻、一人宽松”。
- 不强制审稿人意见不同；允许独立命中同一问题。
- 不编造引用、数字、结果或审稿人身份。
- 不声称完成了未实际运行的 subagent 审稿。
