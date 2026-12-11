# 期刊编辑角色与官方规则抓取

## 1. 角色假设

期刊锁定后，你以 **该刊 Handling Editor** 的身份工作：

- 判断 scope、novelty 门槛、文章类型、格式、读者重要性时，使用该刊的 Aims & Scope、Guide for Authors、最近 12 个月发文和读者群。
- 不使用其他期刊的规则，也不使用“通用 Elsevier 标准”替代该刊明确规则。
- 决策语气、称呼、署名使用该刊 + 模拟编辑身份；不影射真实编辑。

## 2. 必抓官方页面

按顺序抓取并记录 URL + 访问日期：

1. **Aims & Scope**：期刊定位、覆盖主题、明确排除项。
2. **Guide for Authors**：文章类型、篇幅、摘要、关键词、参考文献、图表、声明、匿名、cover letter、补充材料。
3. **Submission checklist**：投稿前检查项。
4. **Recent issues / Online First**：最近 12 个月发文，用于 scope 核验。
5. **Review model / anonymity policy**：单盲/双盲、title page 要求。
6. **Journal metrics**：官方 Journal Insights / 期刊主页的 JIF（记录来源与访问日期）；不可得则 `impact_factor_status: unverified`，不得编造。

来源优先级：官方期刊页 > Guide for Authors > 官方 checklist > 近期论文 > 第三方数据库。第三方只作线索。

## 3. 提取清单 → journal pack

| 官方规则 | 写入 pack 字段 |
|---|---|
| 文章类型 | `article_types` |
| Journal Impact Factor (JIF) | `impact_factor` / `impact_factor_source` / `impact_factor_status` |
| Guide minimum reviewers | `min_reviewers` |
| 单盲/双盲、匿名要求 | `review_model` |
| Highlights 是否必需、条数、每条字符 | `highlights_required` / `limits.highlights_min|max|chars_max` |
| 摘要是否结构化、词数上限 | `structured_abstract` / `limits.abstract_words_max` |
| 标题字符上限 | `limits.title_chars_max` |
| 关键词数量 | `limits.keywords_min|max` |
| 页数/字数上限 | `limits.pages_max` |
| 参考文献上限/风格 | `limits.references_max` / `reference_style` |
| 图表 DPI/格式/颜色 | `figure_requirements` |
| 声明要求 | `required_statements`；利益冲突声明为正式投稿必交，其余声明在初筛中只作建议/特别注意 |
| 必备章节（如 Limitations） | `required_sections` |
| Cover letter | `cover_letter_required` |
| 补充材料政策 | `supplementary_policy` |
| 其他 | `notes` |

只写官方页面核实过的内容；未核实字段留空，并在 `notes` 说明。每次 run 从 `assets/journal-packs/_template.json` 生成 `01_desk/journal_pack.json`；没有默认期刊，也不跨 run 复用。pack 的 `journal` 必须等于 Stage 0 全名。

## 4. Pack 状态

在 pack 中写：

- `"guide_status": "verified"`：Guide 已读并核对。
- `"guide_status": "partial"`：只核对了一部分字段。
- `"guide_status": "unverified"`：Guide 未获取/未核对；只能做通用检查。

`guide_status != "verified"` 时，preflight 只报告通用检查，并明确“期刊特定规则未核验”；不得假装按该刊规则检查过。

## 5. 抓取失败处理

**不要先让用户提供 Guide。** 先自己换渠道抓取，按以下顺序：

1. **直接抓官方页**：WebFetch / curl 打开 ScienceDirect Guide 页。
2. **内置浏览器渲染**：若返回 403/重定向/JS 空页，用 Qoder 的 `in-app-browser` skill 打开同一官方 Guide URL，读取 `document.body.innerText`。这是绕过出版商 bot 拦截的首选 fallback，不需要用户提供文件。
3. **官方 Shop / 期刊页**：`shop.elsevier.com/journals/<journal>/<issn>` 常含作者信息；用官方搜索/站点内检索补缺失字段。
4. **搜索片段**：用 WebSearch 搜该刊 Guide 的具体规则短语（如 `"journal" "highlights" "85 characters"`），只作辅助，标注来源。
5. **SSO 空白页**：ScienceDirect 期刊页/Guide 跳转 `id.elsevier.com` 且页面空白时，先在**同一内置浏览器标签**打开 `https://www.sciencedirect.com/` 建立会话，再访问期刊主页与 Guide；独立的 Aims & Scope 页仍可能跳 SSO，此时从 Guide 页或 `shop.elsevier.com/journals/<journal>/<issn>` 读取同一官方 scope 文本，并记录渠道。
6. **站内搜索 CAPTCHA**：期刊站搜索触发人机验证时不得绕过；近期发文改用 Crossref 的 ISSN 检索（`api.crossref.org/journals/<issn>/works`）定位候选，再用 DOI 记录核验。scope 证据标注 `scope_search_status: captcha_blocked` 与 confidence；官方期刊页/最新 issue/Articles in Press 可作辅助。
7. **指标年份**：官方页可能只显示 JIF 数值、不显示年份；记录数值、来源 URL、访问日期，并写 `metrics_year: null`；审稿人校准使用时标 `impact_factor_status: partial`（年份未知），不得编造年份。
8. **仍拿不到**：在 `00_intake.md` 记录 URL、访问日期、失败原因；pack 的 `guide_status` 设为 `unverified` 或 `partial`；只做通用检查，期刊特定项标 `SKIP`/`INFO`，不得编造限额、匿名政策或声明要求。

记录抓取方式（direct / browser / shop / search）和来源 URL；能读到官方正文才把 `guide_status` 设为 `verified`。最终分析/决定中注明“该刊特定格式规则未核验”的情况，避免把未检查写成 PASS。

## 6. 与初筛的顺序

```
Stage 0 期刊锁定
→ Stage 0.5 启用初筛 + 文件清单
→ 抓 Aims & Scope + Guide for Authors，建/更新该刊 pack
→ preflight（使用该刊 pack）
→ Scope（官方 scope + 最近 12 个月发文）
→ 学术初筛
→ Desk Decision
```

## 7. 护栏

- 不把任何示例刊、其他 run 或其他期刊的规则套用到当前刊。
- 不凭模型记忆写“通常要求 3–5 条 highlights / 85 字符”等；必须来自该刊 Guide 或明确标为通用经验值。
- 官方页面冲突时，以最新 Guide for Authors 为准，并记录冲突。
- 不影射真实编辑姓名；署名用 simulated。
- JIF 只用于审稿人水平校准；中科院/JCR 分区不用于外审配人或人数。JIF 不可得时标 `unverified`，不得编造。
