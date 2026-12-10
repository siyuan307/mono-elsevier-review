# 桌拒理由库与决策渲染

## 1. 原则

- 桌拒理由由初筛结论决定，不写死 novelty；从理由库选主因（1 个）+ 次因（最多 2 个）。
- 每个理由必须有稿件证据；scope 要有官方 scope 原文 + 最近 12 个月期刊官网检索（0 相似），novelty 要有前作 DOI/URL/日期。
- **Scope 不能只看官方文本**：用稿件关键词查期刊最近 12 个月发文；只要有 1 篇明确相似，就判 `in-scope`，scope 不得作为桌拒理由。
- 格式/语言问题通常走 `Return to Author`；只有在存在实质性主因时，才作为次因出现在桌拒信里。
- 伦理/诚信问题用中性、事实性措辞；没有核实证据不写具体指控。
- `capacity`（期刊容量/选择性）只作为分析背景，不作为独立桌拒理由。

## 2. 理由库

| code | 中文标签 | 可作主因 | 必要证据 | 信件理由段要点 |
|---|---|---|---|---|
| `scope` | 不在期刊范围 | 是 | 官方 Aims & Scope 原文 + 近 12 个月官网检索 0 相似 + 稿件核心主题 | 稿件核心主题/方法/应用不属于期刊 scope，且近期无同类发文 |
| `novelty` | 创新性不足 | 是 | 近 2–3 年前作 DOI/URL/日期 + 逐点对比 | 与最近工作相比增量不足 |
| `quality` | 质量未达标 | 是 | 具体质量缺口（验证不足/分析不充分等） | 未达到期刊要求的质量水平 |
| `method` | 方法/统计有致命缺陷 | 是 | 具体方法或统计问题 + 位置 | 方法/统计缺陷使结论不可靠 |
| `completeness` | 研究不完整 | 是 | 缺哪些关键实验/对照/数据 | 稿件仍是初步观察，未形成完整研究 |
| `significance` | 意义/读者兴趣不足 | 是 | 增量、读者面、领域重要性论证 | 贡献边际，难以引起本刊读者兴趣 |
| `english` | 英语不可读 | 条件 | 具体不可读段落/全文判断 | 语言未达到外审可读标准；通常只作次因 |
| `format` | 格式/指南不合规 | 否 | preflight FAIL/FLAG + Guide for Authors | 仅作次因；单独出现应 Return to Author |
| `hard_limit` | 硬性限额超标 | 是 | preflight 硬限额 FAIL + Guide 明确限额 | 页数/参考文献/摘要/标题/关键词/highlights 超过 Guide 硬限额；直接拒稿，不分刊级 |
| `ethics` | 伦理/诚信问题 | 是 | 查重/重复投稿/图像授权/作者身份等证据 | 存在未解决的伦理或诚信问题 |
| `compliance` | 投稿不合规或强制披露缺失 | 是 | Guide 明文要求 + 缺失/矛盾材料的具体位置 | 投稿未满足期刊强制披露、作者信息或投稿材料要求 |
| `article_type` | 文章类型不符 | 是 | 期刊收录类型 + 稿件实际类型 | 不属于期刊接受的文章类型 |

## 3. 选择规则

1. 先定主因：哪个理由单独就足以桌拒。
2. 再加次因：最多 2 个，按重要性排序；`format` / `english` 通常放次因。
3. 只有 `format` 没有实质主因 → 不要桌拒，改 `Return to Author`；但页数、参考文献、摘要词数、标题字符、关键词数量、highlights 条数/字符等 **硬性限额** 触发时，改用 `hard_limit` 作主因，直接 Desk Reject。
4. `english` 作主因仅限“无法评估学术内容”；否则作次因。
5. `novelty` 没有前作证据 → 不能作主因，改记 `unverified`。
6. `scope` 没有官方 scope 原文 → 不能作主因。
7. 主因/次因必须与 Decision Ledger 一致；不得为了写信临时加理由。
8. `scope` / `novelty` 作次因时用弱化措辞：scope 用 “borderline fit”，novelty 用 “incremental”，避免与主因的 “falls within scope” 矛盾。
9. `scope` 理由必须有 `scope_conclusion`：`in-scope` 不能作为桌拒理由；`out-of-scope` 必须是主因；`adjacent` 可作主因或次因。
10. `scope` 作理由前必须完成最近 12 个月官网发文核验：`similar_article_found` → `in-scope`，scope 不能出现在 `reasons`；`no_similar_article` 才允许 `adjacent` / `out-of-scope`。
11. **强制披露/作者信息/投稿材料类问题用 `compliance`，可作主因**：当期刊 Guide 明文要求某项材料、披露或信息，而稿件/投稿包缺失、互相矛盾，或 Guide 明确写明该缺失可能导致桌拒时，编辑可在初筛直接拒稿。典型：cover letter 未回答 Guide 强制问题、data availability 缺失、CRediT 与作者名单不一致、author agreement 未签、必备声明缺失。`format`（纯排版/篇幅/字符数）仍只能作次因，单独出现走 `Return to Author`。
12. **所有已核实的立即拒稿触发点必须写全**：`reasons` 保留主因 1 个 + 次因最多 2 个用于决策结构；其余触发点写入 `additional_triggers`，决定信（EN/ZH）与桌拒分析必须逐条列出，不得只写主因或只列前三项。每条都需 `evidence / where / source / finding_zh / fixes_zh`，附加项还需 `finding_en`。
13. **硬性限额不分刊级直接拒稿**：只要 preflight 以高置信度确认某项 Guide 硬限额超标（页数、参考文献、摘要词数、标题字符、关键词数量、highlights 条数/字符），`hard_limit` 可作主因并直接 Desk Reject；不得因为“可修复”降级为 Return to Author。非限额的排版/材料问题仍按 `format` / `compliance` 处理。

## 4. 决策 JSON

初筛结束后写 `01_desk/desk_decision.json`，再用渲染器生成文件：

```json
{
  "manuscript_id": "SIM-2026-0001",
  "title": "Manuscript title",
  "title_zh": "中文标题（可选；中文信/分析优先使用）",
  "journal": "Journal full name",
  "author_name": "Corresponding author name",
  "decision": "desk_reject",
  "primary_reason": "novelty",
  "secondary_reasons": ["scope", "format"],
  "journal_scope_focus": "the journal's stated scope focus",
  "scope_recent_search": {
    "window": "2025-12-10..2026-12-10",
    "keywords": ["image fusion", "state space model"],
    "matches": [
      {
        "title": "Recent similar article title",
        "date": "2026-11",
        "doi": "10.1016/j.example.2026.000000",
        "url": "https://doi.org/10.1016/j.example.2026.000000"
      }
    ],
    "verdict": "similar_article_found | no_similar_article"
  },
  "reasons": [
    {
      "code": "novelty",
      "role": "primary",
      "evidence": "Manuscript evidence and prior-work comparison",
      "where": "Abstract; §1; Fig. 2",
      "source": "Prior work DOI/URL, date",
      "confidence": "high",
      "finding_zh": "完整中文句子：为什么这构成本刊的 novelty 不足。",
      "fixes_zh": ["具体修改建议 1", "具体修改建议 2"],
      "short_reason_en": "the contribution is an incremental extension of recent work",
      "short_reason_zh": "贡献相对近期工作只是增量扩展"
    }
  ],
  "preflight_summary": "技术预检结论摘要",
  "scope_conclusion": "in-scope / adjacent / out-of-scope",
  "scope_summary": "Scope 核验摘要",
  "academic_summary": "学术初筛摘要",
  "additional_triggers": [
    {
      "code": "format",
      "label_en": "Reference limit",
      "finding_en": "68 references exceed the journal limit of 50.",
      "finding_zh": "参考文献 68 条，超过期刊上限 50 条。",
      "evidence": "References [1]-[68]",
      "where": "References",
      "source": "Guide for Authors, accessed 2026-12-10",
      "fixes_zh": ["压缩至 50 条以内。"]
    }
  ],
  "submission_file_advisory": {
    "accepted_input_formats": ["pdf", "docx", "tex", "md", "txt"],
    "unacceptable_formats": ["PDF as the sole manuscript source file"],
    "unacceptable_formats_zh": ["真实投稿时仅提供 PDF 作为主稿源文件"],
    "required_files": ["Editable manuscript source (.doc/.docx or .tex)", "Separate highlights file", "Signed author agreement"],
    "required_files_zh": ["可编辑主稿源文件（.doc/.docx 或 .tex）", "单独的要点文件", "全体作者签署的作者协议"],
    "notes": "Input format does not affect the screening decision.",
    "notes_zh": "输入格式不影响初筛决定。"
  },
  "resubmission_advice_zh": "重投/改投建议",
  "uncertainties_zh": ["仍需人工确认的点"]
}
```

- `additional_triggers`：可选数组，用于承载主因/次因之外的全部已核实立即拒稿触发点；决定信 EN/ZH 与桌拒分析会逐条渲染。每项必须含 `code / finding_en / finding_zh / evidence / where / source / fixes_zh`；`code` 必须在理由库内。
- `submission_file_advisory`：可选对象，输出层真实投稿文件提示；写明可接受的审阅输入格式、真实投稿不接受的格式、真实投稿必需文件。该提示不进入 `reasons`，不构成拒稿理由；renderer 会生成 `submission_file_advisory_en.md` / `_zh.md` 并写入决定信与分析。中文信/中文 advisory 优先使用 `title_zh`、`unacceptable_formats_zh`、`required_files_zh`、`notes_zh`；缺省回退英文。

- `journal`：必须等于 Stage 0 锁定的期刊全名；渲染前与 `00_intake.md` 的 `Journal Resolution` 核对，不一致就停止。不得写死任何示例刊；`scope_recent_search` 的匹配也必须来自同一期刊。
- `desk_reject`：必须有 `primary_reason` 和至少一个 `reasons` 条目；主因条目必须有 `evidence` / `where` / `finding_zh` / `fixes_zh`。
- `scope_recent_search`：`desk_reject` 含 `scope` 理由时必填，且 `verdict` 必须为 `no_similar_article`；`similar_article_found` 时 `scope_conclusion` 必须为 `in-scope`，且 `scope` 不得出现在 `reasons`。
- `return_to_author`：用 `return_reason_zh` + `required_fixes_zh`（英文信自动生成），不需要 `reasons`。
- `send_for_review`：只需 `manuscript_id` / `title` / `journal` / `author_name` / `decision`；可选 `tracking_url`。
- `reasons` 中的 `code` 必须在理由库内；`secondary_reasons` 不得超过 2 个。

## 5. 输出文件

| decision | 文件 |
|---|---|
| `desk_reject` | `decision_letter_en.md`、`decision_letter_zh.md`、`desk_reject_analysis_zh.md` |
| `return_to_author` | `decision_letter_en.md`、`decision_letter_zh.md` |
| `send_for_review` | `send_for_review_letter_en.md`、`send_for_review_letter_zh.md` |

渲染：

```bash
python scripts/render_desk_decision.py 01_desk/desk_decision.json --out-dir 01_desk
```

## 6. 分析文档结构（仅桌拒，中文）

`desk_reject_analysis_zh.md` 必须与决定信对应：

1. **结论摘要**：决定、主因、次因、置信度。
2. **初筛依据**：技术预检、Scope 结论与最近 12 个月发文核验、学术初筛摘要。
3. **桌拒原因逐条分析**：R1/R2 与决定信理由段顺序一致；每条写“编辑看到的证据 / 为什么构成桌拒 / 对应决定信 / 修改建议”。
4. **全部立即拒稿触发点**：合并主因、次因与 `additional_triggers`，逐条列类别、证据、位置、来源与修改建议；不得省略。
5. **修改优先级**：先主因后次因，再附加触发点，给可执行顺序。
6. **重投/改投建议**：scope 问题优先改投；novelty 问题先补对比与增量；compliance/格式问题先修再投。
7. **仍需人工确认**：不确定项；没有则写“无”。

分析文档用完整中文句子，不用只列关键词；英文引文保留原文，并用中文解释。

## 7. 护栏

- 不编造证据、DOI、scope 原文或审稿意见。
- 不凭官方 scope 文本直接判 scope 不符；必须先查最近 12 个月官网发文，有相似文章即 `in-scope`。
- 不把 `capacity` 写成唯一理由；它只能解释“达标但不够好”的背景。
- 不把格式问题写成学术质量结论；格式单独出现时走 Return to Author。
- 伦理问题只写已核实事实，不写猜测。
- 信件中的期刊名一律用 Stage 0 锁定值；作者称谓不猜性别；编辑署名用 simulated。
