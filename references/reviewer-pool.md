# 审稿人池、人数与水平校准

> 本文件是模拟经验规则，不是 Elsevier 官方政策。审稿人从同一读者池随机抽取：同一大类领域、相近水平、同一张评审表。差异来自独立阅读和注意力，不来自预设的“攻击点”。

## 1. 硬原则

1. 同一稿件、同一轮：所有审稿人同 broad field、同 reviewer level、同 review form、同一套问题。
2. 不分配“方法 / 统计 / 应用 / 写作”角色；每个人都评全文，不允许只审一个维度。
3. 允许核心问题自然重叠；禁止抄袭措辞；不为了“看起来不同”而硬造意见。
4. 审稿人水平随期刊 JIF 提升；分区（中科院/JCR）只作期刊元数据，不决定人数或水平。
5. 非顶刊首轮不少于 3 人；顶刊至少 5 份完成审稿。Guide 明确 minimum 更高时从 Guide。

## 2. 人数规则

```
guide_min = pack.min_reviewers   # 仅当 guide_status == "verified" 时有效
top_tier = reviewer_level in {"L4", "L5"} or (impact_factor is not None and impact_factor >= 8.0)
target = 5 if top_tier else 3
n = max(target, guide_min or target)
```

| 情形 | 目标完成报告数 | 邀请模拟 |
|---|---|---|
| 非顶刊（L1–L3 或 JIF < 8） | 3 | 4–6 人，按接受率补足 3 份 |
| 顶刊（L4–L5 或 JIF ≥ 8） | **至少 5** | 8–10 人，按接受率补足 5 份 |
| Guide 未核验 / 未写 minimum | 非顶刊 3；顶刊 5 | 同上 |
| Guide minimum 更高 | 按 Guide | 按接受率放大 |
| 用户覆盖 | 非顶刊不得少于 3；顶刊不得少于 5 | 用户值优先 |
| 决定级冲突 | 追加 R_adj（同池同 level） | 非顶刊上限 5；顶刊上限 7 |
| 压力测试 | 用户明确要求时可到 10 | 不得默认 |

“10 条审稿记录”按**多轮累计**处理，不按单轮 10 人处理。`active_reviewers` 与 `reviewer_records` 分开记账。顶刊的 5 是**完成报告数**，不是邀请数；邀请 8–10 人才能稳定拿到 5 份。

## 3. JIF 与审稿人水平

JIF 只用于校准**同一 run 内的审稿深度**；不同学科的 JIF 不可直接比较。阈值是模拟刻度，不是 Elsevier 官方分级。

| Level | JIF | 经验定位 | 审查深度（写入 prompt 的 level_expectation） |
|---|---|---|---|
| L1 | < 2.5 | 早期/中级 | 扎实的领域知识；重点看正确性、证据、清晰度；对前沿 novelty 保持保守 |
| L2 | 2.5 – 4.9 | 中级 | 检查近期相关工作、实验严谨性和可复现性 |
| L3 | 5.0 – 7.9 | 有经验 | 深入检查 novelty、方法、统计和可复现性 |
| L4 | 8.0 – 11.9 | 资深 | 检查基本假设、领域定位、缺失对比和强 baseline |
| L5 | ≥ 12.0 | 领域领先 | 检查贡献是否达到领域级、是否漏掉最强前作、核心主张能否经受对抗性质疑 |

补充：

- `top_if_threshold = 8.0` 是模拟默认值：L4/L5 或 JIF ≥ 8 视为顶刊，至少 5 份完成报告。若用户或期刊有明确的“顶刊”定义，覆盖此阈值。
- 所有 level 都必须完成**同一张完整 review form**；level 只改变审查深度，不改变审查范围。
- JIF 不可得时：`reviewer_level = L3`，`impact_factor_status = "unverified"`，在配人备忘中注明“未校准，按 L3 模拟”。
- 不把 JIF 写进审稿人 prompt，避免审稿人因期刊声望调整宽严；只给 `reviewer_level` 和 `level_expectation`。
- 不用中科院分区或 JCR 分区替代 JIF 校准。

## 4. 审稿人池

每次 run 生成 `02_assignment/reviewer_pool.json`。池中 8–12 人，全部同 broad field、同 level（顶刊建议 10–12 人，便于抽出 5 份完成报告）。

```json
{
  "journal": "<journal full name>",
  "impact_factor": null,
  "impact_factor_status": "unverified",
  "top_if_threshold": 8.0,
  "is_top_tier": false,
  "reviewer_level": "L3",
  "level_expectation": "<copy the L3 expectation from the table above>",
  "reviewer_count": 3,
  "reviewer_count_basis": "non-top: minimum 3; Guide minimum not verified",
  "reviewers": [
    {
      "reviewer_id": "R1",
      "broad_field": "<same broad field>",
      "level": "L3",
      "seniority": "experienced",
      "review_experience": "experienced",
      "subfield_familiarity": ["<optional>"],
      "conflict_of_interest": "none"
    }
  ]
}
```

字段限制：

- 只写 `broad_field`、`level`、`seniority`、`review_experience`、`subfield_familiarity`、`conflict_of_interest`。
- 不写 `focus`、`attack_point`、`tone`、`severity_bias`、`P1–P6`。
- `subfield_familiarity` 只影响阅读深度，不决定结论；所有人仍然评全文。
- 同一轮所有审稿人 level 相同；不允许 L1 和 L5 混在一轮。

## 5. 抽取与配人

1. 从池中随机抽 n 人，不放回。
2. 做 COI 筛查：作者同单位、近期合作、师生、竞争关系、利益冲突；不合格则重抽。
3. 记录 `reviewer_count_basis`、`impact_factor`、`impact_factor_status`、`reviewer_level`。
4. 写 `02_assignment/assignment_en.md` 与 `_zh.md`：人数依据、JIF/level、池抽取、邀请-接受模拟、匿名与保密。
5. 标记“模拟配人，不是 Elsevier 官方规则”。

禁止：

- 手挑“一个方法、一个统计、一个应用”的互补组合。
- 为了制造分歧，指定一人苛刻、一人宽松。
- 把“不同审稿人不得重复同一意见”作为硬规则；独立命中同一问题是正常共识。

## 6. 追加审稿人 R_adj

触发与仲裁规则见 `reviewer-protocol.md`。默认：

- 从同一池、同一 level 再抽 1 人，记为 `R_adj`；实际公开编号接在当前最大编号之后。
- R_adj 不看已有审稿报告，只看稿件 + 中立争议问题。
- 不告诉 R_adj“你是来打破僵局的”，只让它独立回答争议问题。
- 只有争议点超出池子的共同专长时，才加一个 specialist；标注 `editor_requested_expertise`，不当作常规审稿人。
- R_adj 后仍冲突：编辑/AC 裁决，不再无限加人；非顶刊常规上限 5，顶刊常规上限 7，压力测试最多 10。

## 7. 多轮与台账

每轮维护 `02_assignment/reviewer_ledger.json`：

| 字段 | 含义 |
|---|---|
| `reviewer_id` | R1、R2、R3、R4、R5…；追加仲裁为 R_adj |
| `level` | 本轮 level |
| `round` | 1、2、3… |
| `role` | initial / replacement / adjudicator / re-review |
| `status` | invited / accepted / declined / completed / dropped |
| `replacement_for` | 替换谁；无则 null |
| `cumulative_record` | 该审稿人在本稿全部轮次的累计记录序号 |

台账同时记录 `active_reviewers`（本轮实际审稿人）与 `reviewer_records`（累计记录）。多轮累计到 10 条是正常的；单轮 10 人不是默认。

## 8. 禁止事项

- 不按分区配人数或定水平。
- 不写“主要攻击点”“语气”“典型 confidence”等预设偏好。
- 不强制审稿人意见不同。
- 不把低水平审稿人设置为“只会看写作”，也不把高水平审稿人设置为“只会看 novelty”。
- 不让所有审稿人只读摘要或只读部分章节。
