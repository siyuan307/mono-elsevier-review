# 编辑初筛中的期刊 Scope 核验

> 本文只覆盖 Scope。技术预检、学术评估与 Desk Decision 的完整流程见 `desk-screening.md`。

## 1. 目的与边界

- 目的：用目标期刊的官方 scope + 最近 12 个月实际发文，判断稿件“是否属于这个刊”，为 Desk Decision 提供证据。
- 这是编辑初筛，不是外审：编辑看 scope、新颖性、完整性、伦理、格式；技术细节由外审审稿人判断。
- 术语：本阶段产出 **Desk Decision（初筛决定）**；Elsevier 语境里的 **First Decision / Initial Decision** 通常指外审后的第一轮决定，不要混用。
- Scope 不符是独立的 Desk Reject 理由；scope 符合不保证送审。**只看 scope 文本、不查最近发文，不能判 scope 不符。**

## 2. 取据

期刊锁定后，先联网取官方 scope，不得凭记忆：

1. ScienceDirect 期刊主页的 **Aims & scope** 页；用期刊名 + `aims and scope site:sciencedirect.com` 定位，不要手拼不确定的 URL。
2. **Guide for Authors**：文章类型、篇幅、图表、伦理要求。
3. 最近 12 个月已发表文章：用稿件关键词在期刊官网检索，记录匹配；这是 scope 判定的必要证据（见 2.1）。
4. 来源优先级：官方期刊页 > Guide for Authors > 近期论文 > 第三方数据库。第三方信息只作线索。
5. 记录每个来源的 URL 与访问日期；取不到官方 scope 时标注“scope 未核验”，降低结论置信度，不得编造。

### 2.1 最近 12 个月发文核验（必做）

1. 从题目/摘要/关键词提取 2–5 个检索词（如 `image fusion`、`state space model`、`complex scenes`）。
2. 在 **Stage 0 锁定的那个期刊**的官方站（ScienceDirect journal search / 最新 issue / Online First）检索，窗口为投稿日前 12 个月；不得用其他刊的近期文章作为本刊 scope 证据。
3. 记录每个匹配：标题、日期、DOI/URL、匹配词、regular article / special issue。
4. 判定：
   - **≥1 篇明确相似**（同核心主题/方法/应用）→ `in-scope`；**只要有，scope 就不能作为桌拒理由**。
   - **0 篇相似** → 再结合官方 Aims & Scope 判 `adjacent` / `out-of-scope`；scope 理由必须附“检索词 + 窗口 + 0 结果”记录。
   - 只有 special issue 匹配 → 可判 `in-scope`，但标注“special issue evidence”。
5. 只用官方期刊站/DOI 页面作为主证据；Crossref/ScienceDirect 元数据用于补日期/DOI；第三方站点只作线索。
6. **取据受阻**：期刊站搜索触发 CAPTCHA 时不得绕过；记录 `scope_search_status: captcha_blocked`，改用 Crossref 的 ISSN 检索定位候选，再用 DOI 记录核验；官方期刊页 / 最新 issue / Articles in Press 可作辅助。SSO 空白页按 `journal-editor-setup.md` 的会话建立步骤处理。0 相似结果不能建立在“没检索”之上。

## 3. Scope 卡

写入 `01_desk/screening_en.md` / `screening_zh.md`（EN/ZH 对应）：

```markdown
## Journal Scope Profile
- Journal: <full name> (ISSN <...>)
- Sources:
  - Aims & scope: <URL> (accessed <YYYY-MM-DD>)
  - Guide for Authors: <URL>
  - Recent articles sampled: <3–5 titles / URLs>
- Mission / scope statement: <key quotes>
- Covered topics: <...>
- Article types: <Research Article / Review / Short Communication / ...>
- Method / application boundaries: <...>
- Explicit exclusions: <...>
- Uncertainties: <...>
```

## 4. 稿件画像

从稿件提取，不引用作者自夸，只记录可核验内容：

- 研究问题与对象
- 方法/技术路线
- 数据、实验、验证方式
- 应用领域/场景
- 贡献类型：理论、方法、系统、实验、综述
- 文章类型与篇幅
- 作者声称的期刊契合点（仅作线索，不作为 scope 证据）

### 5.1 Recent Publication Check

| Keyword | Window | Journal site query | Matches (title/date/DOI) | Verdict |
|---|---|---|---|---|
| image fusion | <YYYY-MM-DD..YYYY-MM-DD> | <journal site search URL> | <title, date, DOI> | similar found / none |

## 5. Scope Fit Matrix

| Manuscript element | Evidence (section/page) | Scope requirement / quote | Source | Verdict |
|---|---|---|---|---|
| Problem: ... | Abstract; §1 | "..." | Aims & scope URL | match / adjacent / mismatch |
| Method: ... | §3 | ... | ... | ... |
| Application: ... | §5 | ... | ... | ... |
| Article type: ... | — | "..." | Guide for Authors | ... |

判定口径：

- `match`：核心问题/方法/应用与 scope 明示主题一致，文章类型被收录。
- `adjacent`：相关但期刊 scope 更偏另一类方法/应用，或稿件只有部分要素落在 scope 内。
- `mismatch`：核心问题不在 scope，或属于明确排除范围。

总体结论：`in-scope` / `adjacent` / `out-of-scope`，用 2–4 句说明最关键的一条 match 与一条 mismatch。

## 6. 与初筛决定组合

| Scope 结论 | 新颖性/完整性 | 常见 Desk Decision |
|---|---|---|
| in-scope | 强 | Send for Review |
| in-scope | 弱/有致命漏洞 | Desk Reject（新颖性/完整性）；格式或材料缺失才 Return to Author |
| adjacent | 强 | Send for Review（编辑裁量，可在送审备注中提示范围风险） |
| adjacent | 弱 | Desk Reject |
| out-of-scope | 任意 | Desk Reject（scope），给转投方向 |

注意：

- `in-scope` 的依据可以是官方 scope 文本，也可以是最近 12 个月有相似发文；**有相似发文时不得判 scope 不符**。
- `adjacent` / `out-of-scope` 若作为桌拒理由，必须先有 recent check 的 **0 相似结果**；否则只能记 `in-scope`。
- `Return to Author` 只用于补材料/改格式，不用于 scope 或新颖性不足。
- 桌拒信里若主因是 scope，必须同时引用 scope 要点和“最近 12 个月 0 相似发文”的检索记录，不能只写“不适合本刊”。
- 送审不是“scope 通过”的同义词；scope 通过后仍要看新颖性、完整性、伦理、格式。

## 7. 证据与护栏

- Scope 结论必须能追溯到官方原文 + 最近 12 个月发文核验；引用关键句，不只用二手概括。
- Recent check 必须记录检索词、时间窗口、期刊站查询、匹配标题/日期/DOI；0 结果也要记录。
- 稿件证据必须定位到章节/页码/行号/图表。
- 不把“期刊最近发过类似文章”当作 scope 的唯一依据；它只是辅助。
- 不把特刊 scope 当作正刊 scope；特刊需单独记录。
- 不编造 scope、ISSN、分区、影响因子。
- 双盲期刊：scope 分析不得引用作者身份信息。

## 8. 示例（结构示意）

| 稿件要素 | 稿件证据 | Scope 要求/原文 | 来源 | 判定 |
|---|---|---|---|---|
| 问题：红外弱小目标检测 | 摘要；§1 | scope 覆盖红外成像与图像处理 | Aims & scope | match |
| 方法：纯数据驱动检测网络 | §3 | 期刊近两年以器件/物理表征为主 | 近期论文抽样 | adjacent |
| 应用：地面观测系统 | §5 | scope 提到系统与应用 | Aims & scope | match |

总体：`adjacent`；若新颖性强可送审，否则桌拒并建议转投方法类期刊。具体结论必须以实际抓取的 scope 为准。
