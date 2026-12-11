# 编辑初筛（Desk Screening）设计

> 期刊锁定后，以该刊 Handling Editor 身份先抓官方 Aims & Scope + Guide for Authors，建/更新该刊 pack；见 `journal-editor-setup.md`。

## 0. 启用确认与文件清单

期刊锁定后、进入 Intake 前，先问：`是否启用编辑初筛（Desk Screening）？`

- `full` 模式默认询问；`stage` 模式用户点名初筛时跳过询问；`real` 模式默认不启用。
- 启用后向用户索要文件；至少收到 **manuscript** 才开始 Stage 1。

| 文件 | 要求 | 说明 |
|---|---|---|
| **manuscript** | 必需 | 主稿 PDF / DOCX / TeX / Markdown |
| **abstract** | 建议 | 已包含在主稿中则不单独索要；缺失不阻断 |
| **highlights** | 建议/按刊要求 | 3–5 条，通常每条 ≤85 字符；缺失只标记 |
| **cover letter** | 建议/按刊要求 | novelty、fit、未一稿多投；缺失不阻断 |
| **title page / 作者信息** | 建议/随稿件提供 | 单盲可随稿件；双盲提供匿名版 |
| **figures / tables** | 建议 | 与主稿分开且影响判断时提供 |
| **supplementary** | 建议 | 有补充材料、数据集或代码时提供 |
| **declarations** | 利益冲突声明正式投稿必须提交；初筛缺失只标记 | funding / data & code / ethics / AI use / author contributions 等其余声明全部作为建议与特别注意，不强制、不阻断、不桌拒 |

- 若触发消息已提供文件，直接列“已收到/仍缺”清单，不重复索要。
- 缺失 `abstract` / `highlights` / `cover letter` 等只记录并在建议中提醒，不阻塞初筛。
- 利益冲突声明是正式投稿必交项；缺失时 preflight 只标 FLAG，初筛继续，并必须在报告和 Real Submission File Advisory 中提醒“正式投稿必须提交”。其余 declarations 项目一律作为建议/特别注意。
- 记录到 `00_intake.md` 的 `## Desk Screening Input`：开关、文件路径、缺失项、用户说明。
- 初筛完成后先向用户报告；`Send for Review` 必须经 Stage 1.5 用户确认后才能进入审稿人审稿，不得自动送审。
- 跳过：记录 `desk_screening: skipped`，不生成 Desk Decision；先报告已跳过初筛并询问是否进入审稿人审稿，用户确认后才进入 Stage 2。

## 1. 目标与边界

- 本阶段产出 **Desk Decision（初筛决定）**：`Desk Reject` / `Return to Author` / `Send for Review`；不是外审后的 First Decision。
- 初筛分三层：**技术预检 → Scope 核验 → 学术初筛**。前两层可用证据和脚本固化；第三层是编辑判断，必须给证据。
- 技术预检不判断 scope、novelty、科学质量；学术初筛不做完整外审。任何“未检查”必须写成 `SKIP`，不得默认通过。
- 初筛结论必须可追溯：稿件位置 + 原文引文 + 期刊官方来源（URL/访问日期）+ 置信度。

## 2. 技术预检（Technical Preflight）

### 2.1 运行

```bash
python scripts/preflight_desk.py <manuscript> \
  --pack 01_desk/journal_pack.json \
  --journal "<Stage 0 full name>" \
  --submission-dir "<folder with cover letter / declarations / CRediT / author agreement / highlights>" \
  --highlights <highlights file> \
  --cover-letter <optional> --declarations <optional> \
  --credit <optional> --author-agreement <optional> \
  --out 01_desk/preflight_zh.md
```

- `<manuscript>` 支持 PDF / DOCX / TeX / Markdown / TXT；**输入格式不构成拒稿理由**。
- `--submission-dir` 会按文件名自动发现 cover letter、declarations、CRediT、author agreement、highlights；显式参数优先。
- 未提供投稿包时，脚本只报告稿件内能检查的项目；包级声明缺失用 FLAG/INFO，不冒充稿件内 PASS。

支持 `.tex`、`.md`、`.txt`、`.docx`、`.pdf`；PDF 文本提取失败时脚本明确报 `SKIP`，不猜内容。`--blind` 追加双盲匿名检查。没有 pack 时先复制 `_template.json`；省略 `--pack` 时声明/限额只报 FLAG/INFO，不会误判 FAIL。

### 2.2 检查项

| 检查 ID | 查什么 | 常见严重度 |
|---|---|---|
| `TXT-EXTRACT` | 能否提取正文 | FAIL |
| `DOC-TITLE` | 标题是否存在；`title_chars_max` | FAIL / FLAG |
| `DOC-ABSTRACT` | 摘要是否存在、长度、`structured_abstract` | FAIL / FLAG |
| `DOC-KEYWORDS` | 关键词是否存在；`keywords_min/max` | FAIL / FLAG |
| `SECTION` | `required_sections` 是否出现（如 Limitations、Data availability） | FAIL |
| `HIGHLIGHTS` | `highlights_required`、条数 min/max、每条字符上限 | FAIL / FLAG |
| `DOC-REFERENCES` | 参考文献段是否存在、条目数、`references_max` | FAIL / FLAG |
| `REF-STYLE` / `FIG-REQ` / `SUPP` / `COVER` | 参考文献风格、图表 DPI/格式、补充材料政策、cover letter | SKIP / FLAG（人工核对） |
| `REF-CITED` / `REF-UNRESOLVED` | 正文引用与文献表是否对应；TeX cite key 是否可解析 | FAIL / SKIP |
| `REF-COUNT` | 参考文献条目解析置信度；PDF/多行文献按行计数时提示人工核对 | FLAG |
| `AUTHOR-CONSISTENCY` | 稿件作者块与 CRediT 名单是否一致（启发式） | FLAG |
| `COVER-Q` | cover letter 是否逐项回答 pack 的强制问题 | FLAG / INFO |
| `SUBMISSION-FILES` | 投稿包是否含 cover letter / declarations / CRediT / author agreement；Agreement 是否签名 | 缺利益冲突声明 FLAG；其余 INFO 建议 |
| `SOURCE-FORMAT` | 输入格式只作审阅；真实投稿源文件要求另出 advisory，不判拒稿 | INFO |
| `METRICS` | JIF 已记录但缺年份/来源日期 | INFO |
| `HARD-LIMIT` | 汇总所有已确认的硬性限额超标（页数/参考文献/摘要/标题/关键词/highlights），可直接作为 `hard_limit` 桌拒主因 | FAIL |
| `FIG-TABLE` | 图/表题注数量、编号连续性、正文是否引用 | FLAG / INFO |
| `STMT` | 数据/代码可用性、利益冲突、基金、伦理、AI 使用、作者贡献 | 缺利益冲突声明 FLAG；其余 INFO 建议 |
| `ANON` | 双盲时作者信息、邮箱、个人链接、致谢、基金、文件元数据 | FAIL / FLAG |
| `LEFTOVER` | 未清理标记（TO-DO、TBD、FIXME）/占位符、修订痕迹、批注 | FLAG |
| `LEN` | 页数、总词数、摘要词数；与 pack 限额比较 | FAIL / INFO |
| `META` | PDF/DOCX 文件元数据中的作者/标题 | FAIL（双盲）/ INFO |

`STMT` / `ANON` / `REF-CITED` 是文本启发式：命中与未命中都要人工确认，脚本不做法务级判断。

### 2.3 严重度语义

- `FAIL`：确定的技术硬伤或已核实诚信问题。纯技术/排版/篇幅类通常 `Return to Author`；伪造、重复投稿、已核实作者身份/贡献矛盾、身份泄露且无法匿名化等可按 `compliance` / `ethics` 处理。**缺声明、缺 CRediT、缺 Author Agreement 等文件缺失本身不得作为 Desk Reject 理由。**
- **输入格式不判 FAIL**：PDF / DOCX / TeX / MD / TXT 均可作为审阅输入；PDF 只出 `SOURCE-FORMAT` INFO，真实投稿的源文件要求写入 Real Submission File Advisory。
- **包级声明**：利益冲突声明是正式投稿必交项；缺失只标 FLAG，初筛继续，并提醒正式投稿必须提交。其余声明在单独文件或稿件中找到时记 INFO；缺失一律作为建议/特别注意，不阻断、不桌拒。
- `AUTHOR-CONSISTENCY` / `COVER-Q` / `SUBMISSION-FILES` 是启发式：FLAG 需编辑核对；只有已核实的身份/贡献矛盾或诚信问题才写入 `compliance` / `ethics`，不能把脚本猜测或文件缺失直接当桌拒结论。
- `FLAG`：需要编辑人工确认的疑点；不得直接当 FAIL。
- `INFO`：统计信息。
- `SKIP`：脚本无法可靠检查；必须在 `screening_zh.md` 里人工补查，禁止写成 PASS。

## 3. Scope 核验

沿用 `references/scope-screening.md`，但**不能只看官方 scope 文本**：

1. 从稿件题目/摘要/关键词提取 2–5 个检索词；在 **Stage 0 锁定的期刊**官方站检索最近 12 个月（窗口 = 投稿日前 12 个月），记录 `Recent Publication Check`（标题/日期/DOI/URL/是否 special issue）。不得用其他刊的近期文章作为本刊 scope 证据。
2. **≥1 篇明确相似**（同核心主题/方法/应用）→ `in-scope`；scope 不得作为桌拒理由。
3. **0 篇相似** → 再取官方 Aims & Scope 与 Guide for Authors，写 `Journal Scope Profile` + `Scope Fit Matrix`，判 `adjacent` / `out-of-scope`；scope 理由必须附“检索词 + 窗口 + 0 结果”记录。
4. `out-of-scope`（且 0 相似）→ 可单独 Desk Reject，并给转投方向；只有 special issue 匹配 → 可判 `in-scope`，标注“special issue evidence”。

## 4. 学术初筛（Academic Assessment）

只做“是否值得送外审”的判断，不做完整外审。每项都必须有稿件锚点；负面结论必须给证据。

### 4.1 Novelty（相对近 2–3 年）

1. 从摘要、引言、贡献列表提取 1–3 条核心贡献。
2. 每条贡献做定向检索（OpenAlex / Semantic Scholar / arXiv / Crossref；至少 2 个来源），截止日期取稿件版本日期。
3. 填表：

| Contribution | Closest prior work (DOI/URL, date) | Delta | Verdict | Confidence |
|---|---|---|---|---|
| C1 ... | ... | ... | novel / incremental / insufficient / unverified | high/medium/low |

4. 只有“读到前作原文 + 与稿件逐点对比”才能判 `insufficient`；检索不到或只凭记忆 → `unverified`，不得据此桌拒。

### 4.2 Completeness

- 是完整研究还是初步观察；设计、开发、测试/评估是否闭环。
- 关键对照、消融、统计检验、数据/代码是否足以支撑主张。
- 缺失重要文献或与领域共识冲突是否被讨论。

### 4.3 Method / Claims

- 方法是否可复现；统计是否规范；结论是否被数据支持。
- 只标“致命到不值得送审”的问题；可修的方法细节留给外审，不在此展开。

### 4.4 Significance / Readership

- 对目标刊读者的重要性；是否只是小扩展、切香肠、边际增量。
- 期刊容量/选择性也是初筛因素：质量达标但“不够好/不够新”仍可能桌拒。

### 4.5 Clarity / Contribution

- 题目、摘要、图、结论能否让编辑在短时间内看清问题、方法、贡献。
- 英语是否可读；不要求完美，但必须能评估学术内容。

### 4.6 Article Type / Ethics

- 文章类型是否符合期刊收录类型（Research Article / Review / Short Communication）。
- 伦理/法律：抄袭、重复投稿、图像/文本授权、作者身份、利益冲突、数据可用性。

## 5. Desk Decision

| 技术预检 | Scope | 学术初筛 | 常见决定 |
|---|---|---|---|
| 纯技术/排版 FAIL 且可修复（非硬限额：缺关键词字段、格式） | 任意 | — | `Return to Author`（不送外审） |
| **硬限额 FAIL**（页数/参考文献/摘要/标题/关键词/highlights 超限） | 任意 | — | **`Desk Reject`（`hard_limit`）；不分刊级，直接拒稿** |
| 已核实作者身份/贡献矛盾、伪造或其他诚信问题 | 任意 | — | `Desk Reject`（`compliance` / `ethics`）；缺声明/缺文件不适用 |
| FAIL 不可修复或诚信问题 | 任意 | — | `Desk Reject` |
| 通过 | out-of-scope | — | `Desk Reject`（scope）+ 转投方向 |
| 通过 | in-scope / adjacent | novelty 不足（有证据） | `Desk Reject`（novelty） |
| 通过 | in-scope / adjacent | 不完整/方法致命缺陷 | `Desk Reject`（quality） |
| 通过 | in-scope | 新、完整、有意义 | `Send for Review` |
| 通过 | adjacent | 新且强 | `Send for Review`（编辑裁量，注明范围风险） |
| 通过 | adjacent | 弱 | `Desk Reject` |

### 5.1 Decision Ledger

在 `screening_en.md` / `screening_zh.md` 写：

| Reason category | Evidence (manuscript) | Source (journal/official) | Confidence | Decision |
|---|---|---|---|---|
| scope / novelty / quality / method / completeness / significance / english / format / ethics / article_type | Sec/Fig/Page + quote | URL + accessed date | high/medium/low | Desk Reject / Return / Send for Review |

### 5.2 决策纪律

- 不得只写“不适合本刊”；必须给具体理由和证据。
- 不得把“未检索到”写成“novelty 不足”；只能写 `unverified`。
- 不得用脚本结果代替编辑判断；脚本只负责技术项。
- 决定前把 Decision Ledger 给用户确认；用户确认后才生成决定信/送审通知。
- 桌拒理由从 `desk-decision-reasons.md` 的理由库选：主因 1 个 + 次因最多 2 个；不写死 novelty；`format` 单独出现只能 `Return to Author`。
- **声明与文件缺失**：利益冲突声明缺失只标 FLAG 并提醒正式投稿必须提交；其余声明、CRediT、Author Agreement、cover letter、highlights 等缺失全部进入建议，不阻断、不桌拒。只有已核实的作者身份/贡献矛盾或诚信问题才用 `compliance` / `ethics` 作主因。
- **硬性限额不分刊级**：页数、参考文献、摘要词数、标题字符、关键词数量、highlights 条数/字符等高置信超标时，用 `hard_limit` 作主因直接 Desk Reject；不得因“可修复”改为 Return to Author。
- **全部触发点写全**：`reasons` 之外的其他已核实立即拒稿触发点写入 `additional_triggers`；唯一的编辑决定信必须逐条列出全部触发点，不得只写主因或只列前三项。
- **Real Submission File Advisory**：每个 Desk Decision（Desk Reject / Return / Send）都必须把真实投稿文件提示合并进唯一的编辑决定信；写明哪些输入格式不能用于真实投稿、真实投稿需要哪些文件。该提示是输出层清单，不进入 `reasons`，不再单独生成文件。
- 写 `01_desk/desk_decision.json`（`journal` = Stage 0 全名；理由码、证据、位置、来源、confidence、`finding_zh`、`fixes_zh`），再运行
  `python scripts/render_desk_decision.py 01_desk/desk_decision.json --out-dir deliverables/初筛 --lang auto`。
- 输出：只生成 `deliverables/初筛/editor_decision.md` 与 `editor_decision.docx`。Desk Reject / Return / Send 的决定、理由、初筛说明、全部触发点与真实投稿注意事项都合并在这一个文件中；缺 `python-docx` 时明确报错，不静默降级。
- 送审通知用 B2 的 sample-derived 模板；不复用样例中的真实 tracking UUID、微信签名链接或编辑部签名。

### 5.3 初筛报告与外审确认

- 初筛完成后，先向用户报告：Desk Decision、主因/次因、全部触发点、Scope 结论、学术初筛摘要、产出文件与 Real Submission File Advisory。
- `Return to Author`：报告后结束，不进入 Stage 2。
- `Desk Reject`：报告后必须显式询问“初筛结果为 Desk Reject，是否仍要进入审稿人审稿？”；默认选项为“结束，只保留初筛报告（推荐）”。只有用户明确选择“覆盖初筛结论，继续外审”才执行 Stage 2，并在 `00_intake.md` 记录 `desk_reject_overridden: true`、`override_reason`、`overridden_at`；原初筛结论与决定信保留不变。
- `Send for Review`：报告后用交互式提问询问“初筛结果为送审，是否进入审稿人审稿？”；用户选择“进入外审”后才执行 Stage 2。
- 跳过初筛同样先报告并询问；用户未确认前不得创建 reviewer pool、启动审稿子代理或生成外审文件。

## 6. Journal Pack

`assets/journal-packs/_template.json` 是通用模板，**没有默认期刊**。每次 run 按 Stage 0 锁定的期刊生成 `01_desk/journal_pack.json`；`preflight --journal` 会校验 pack 的 `journal` 与 Stage 0 全名一致。不同期刊不能共用 scope、声明要求或限额。`guide_status` 按 `journal-editor-setup.md` 填写；不是 `verified` 时 preflight 报 `PACK-STATUS` INFO，期刊特定规则只做通用检查。字段：

- `journal` / `issn` / `publisher`
- `official_scope_url` / `guide_for_authors_url` / `guide_status` / `accessed`
- `scope_summary` / `scope_topics` / `scope_boundaries`
- `article_types`
- `review_model`（single-blind / double-blind）
- `required_statements`（preflight 用）
- `limits`（abstract_words_max / title_chars_max / keywords_min / keywords_max / pages_max / references_max / highlights_min / highlights_max / highlights_chars_max）
- `structured_abstract` / `required_sections` / `highlights_required`
- `reference_style` / `figure_requirements` / `supplementary_policy` / `cover_letter_required`
- `cover_letter_questions` / `submission_file_requirements` / `data_availability_policy` / `genai_declaration_policy` / `metrics_year`
- `notes`

只写官方页面核实过的内容；未核实的字段留空并在 `notes` 标注。不要写未经核验的 ISSN、分区或限额。

## 7. 护栏

- 技术预检不是科学评价；scope 通过不等于送审；送审不等于接收。
- 任何“novelty 不足”必须给前作原文/DOI/日期对比；任何“scope 不符”必须引用官方 scope 原文。
- 不把未公开全文发给外部检索/LLM；默认只用标题/摘要/关键词检索，全文外发需用户明确同意。
- 期刊规则因刊而异；pack 覆盖默认值，不确定处标注“经验值/未核验”。
- 初筛结论是模拟编辑建议，不代替真实投稿决策。
