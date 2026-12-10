# 意向期刊识别与模糊匹配

## 1. 原则

- **不写死任何期刊**：适用于 Elsevier 旗下所有期刊；没有本地刊名表，也没有默认刊。
- 先问后查：期刊未锁定，不进入初筛。
- 在线解析 + 用户确认；不靠记忆猜刊名。
- 必须核验出版社为 Elsevier；同名跨出版社要展示出版社与 ISSN。
- 所有解析可追溯：原始输入 → 候选 → 依据 → 用户确认。

## 2. 交互协议

### 2.1 首问

工具：`AskUserQuestion` 或平台等价组件。

- header：`意向期刊`
- question：`请输入你的意向期刊（全名、缩写或关键词均可）`
- options：2–3 个由稿件主题推断的 Elsevier 快捷候选；无把握时给领域常见项；不设默认选中，用户可点 Other 自由输入。
- 此轮只问期刊，不捆绑其他 Intake 问题。
- 若触发消息已含期刊，跳过提问，但首条回复必须报告解析结果。

### 2.2 多候选

question：`“{原始输入}”可能对应多个期刊，请选择目标期刊：`

- options 最多 3 个；label 用全名，description 放常用缩写、学科、ISSN（已核验时）。
- Other 允许输入其他刊名、缩写或序号。
- 连续 2 轮仍无法确定 → 要求提供全名、ISSN 或期刊主页链接，不再循环。

### 2.3 唯一候选确认

`按《{全名}》（{ISSN}，Elsevier）继续？`

- options：`是，继续` / `不是，重新输入`
- 用户否定 → 回到首问。

### 2.4 无结果

`未找到匹配的 Elsevier 期刊。请提供期刊全名、ISSN 或 ScienceDirect 主页链接。`

可给 2–3 个 scope 相近的候选，但必须由用户确认。

## 3. 在线解析流程

1. 用户给出全名、缩写或关键词。
2. 优先运行：

```bash
python scripts/resolve_journal.py "<输入>" --json
```

脚本查询 Crossref 期刊库，只保留 publisher 含 Elsevier 的记录，输出 `decision` 与候选：

```json
{
  "query": "<input>",
  "decision": "auto | confirm | select | web | none",
  "candidates": [
    {"title": "<full title>", "issn": ["<ISSN>"], "publisher": "Elsevier", "score": 0.98}
  ]
}
```

3. 若 `none` / `web`：用 WebSearch 查 `site:sciencedirect.com "<input>"`、ISSN 门户、Elsevier 期刊目录；不要手拼不确定的 URL。
4. 核验**当前官方标题**、出版社、ISSN；注意改名/转刊/停刊，Crossref 可能返回旧标题。
5. 写入 `00_intake.md` 的 `Journal Resolution`。

## 4. 匹配层级

1. **全名精确**：忽略大小写、标点、`&/and`。
2. **缩写/首字母**：如 `ABC` 是否等于标题首字母；由 Crossref 标题动态生成，不依赖本地别名表。
3. **词元包含/前缀**：查询词元是否全部出现在标题中。
4. **编辑距离**：相似度阈值。
5. **中文/译名/研究方向**：不要硬猜；用 WebSearch/期刊官网/ISSN 反查，或请用户给全名。

## 5. 判定

| decision | 条件 | 动作 |
|---|---|---|
| `auto` | 全名精确，且没有“标题是另一候选前缀”的姊妹刊 | 直接锁定 |
| `confirm` | 唯一缩写/别名/模糊候选 | 一次确认 |
| `select` | 多个近分候选；或精确标题是另一候选的前缀 | 弹出多选 |
| `web` | 低分或无候选 | 联网检索 |
| `none` | 联网仍无结果 | 请用户给全名/ISSN/链接 |

注意：

- 精确标题是另一候选的前缀（例如 `A` 与 `A Letters`）时，走 `select`，不自动锁定。
- 缩写命中即使唯一也走 `confirm`。
- Crossref 返回旧标题时，以期刊官网当前标题为准。

## 6. 联网核验

- 官方期刊页 / Aims & Scope / Guide for Authors。
- ISSN 门户核对 ISSN。
- 同名跨出版社：展示出版社与 ISSN，由用户选；非 Elsevier 需确认是否继续。
- 期刊改名/转刊/停刊：用当前官方名；已非 Elsevier 或停刊时标注并确认。
- 不编造 ISSN、出版社、标题。

## 7. 记录

写入 `00_intake.md`：

```markdown
## Journal Resolution
- 用户输入: ...
- 解析方式: online-exact | online-alias | online-fuzzy | web | user-selected
- 置信度: high | medium | low
- 期刊全名: ...
- ISSN: ...
- 出版社: Elsevier
- 官方主页: ...
- 备注: ...
```

后续所有 pack、scope 检索、最近 12 个月发文、信件 `<journal>` 都使用这个全名。

## 8. 边界情况

| 情况 | 处理 |
|---|---|
| 输入是研究方向（如“某领域关键词”） | 说明需要期刊名；可给 2–3 个 scope 相近候选，由用户选 |
| 输入是 ISSN | 按 ISSN 检索 ISSN 门户/ScienceDirect，再确认 |
| 输入是 ScienceDirect 链接 | 从 URL slug 解析期刊，核验后确认 |
| 同名/近名跨出版社 | 展示出版社与 ISSN；非 Elsevier 需确认偏离 |
| 期刊改名/转刊/停刊 | 用当前官方名；已非 Elsevier 或停刊时标注并确认是否继续 |
| 姊妹刊（前缀相同、名称相近） | 视为多候选，弹出选择 |
| 特刊/专刊 | 母刊即目标刊；另记特刊名 |
| 中文译名 | 走联网匹配；无法确认时请用户给英文全名 |

## 9. 示例（占位）

- 用户输入完整官方标题 → `auto`（无前缀姊妹刊时）。
- 用户输入缩写 `ABC` → `confirm`，展示全名与 ISSN。
- 用户输入关键词 `fusion` → 多个候选，`select`。
- 用户输入 `A` 而同库有 `A Letters` → `select`，不自动锁定。
- 本地/Crossref 无结果 → `web`；仍无 → 请用户给全名/ISSN/链接。
