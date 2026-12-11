# 覆盖证明、反证复核与编辑取证审计

## 1. 审稿人覆盖记录

每位审稿人在 `reviewerN.json` 中必须提交 `coverage`：

```json
{
  "whole_paper_read": true,
  "sections": ["Abstract", "Introduction", "Methods", "Results", "Discussion", "Conclusion", "References", "Appendix"],
  "limitations": []
}
```

- `whole_paper_read` 必须为 `true`；只能读取部分材料时，本技能不得伪装成完整外审。
- `sections` 记录实际读过的部分，不用章节数量证明质量，但必须非空。
- `limitations` 记录无法访问的图件、补充材料、代码或数据；无法访问不等于缺陷。

## 2. 反证复核

每条 `major` 或 `fatal` issue 必须包含 `countercheck`：

```json
{
  "strongest_counterevidence": "The strongest passage that could answer the concern.",
  "location": {"section": "Appendix", "page": 12},
  "result": "confirmed",
  "notes": "Why the concern remains after counterchecking."
}
```

- 先找稿件中最可能反驳该问题的段落、证明、图、表或附录，再决定是否保留。
- `result` 只能是 `confirmed` 或 `narrowed`。已被反驳的问题从最终 `issues[]` 删除，不得写成“审稿人发现”。
- 反证复核是减少误报的硬步骤，不是可选的自我提醒。
- `issue_key` 是跨审稿人与跨轮次的稳定身份；聚合优先按 key，相同措辞但不同 key 不合并。

## 3. 冻结与编辑审计顺序

1. 所有审稿子代理返回并通过输出校验。
2. 冻结 `reviewerN.json` 与 `reviewerN_bundle.json`，不再回填审稿人内容。
3. 编辑侧单独执行取证一致性审计，写 `03_round1/aggregation/forensic_audit.json`。
4. 运行审计校验与渲染：

```bash
python scripts/forensic_audit.py 03_round1/aggregation/forensic_audit.json \
  --out-dir 03_round1/aggregation
```

5. 审计的 `journal`、`round`、`manuscript_version` 必须与审稿报告和本轮目录一致；不一致时聚合器拒绝运行。
6. 聚合时传入审计结果：

```bash
python scripts/aggregate_reviews.py 03_round1 \
  --out 03_round1/aggregation \
  --journal "<Stage 0 full name>" --level "<L#>" \
  --audit 03_round1/aggregation/forensic_audit.json
```

## 4. 七层取证审计

每层都必须记录 `passed`、`finding` 或 `not_assessable`：

| 层 | 检查内容 |
|---|---|
| `arithmetic` | 求和、百分比、增量、均值、区间、计数等确定性关系 |
| `metric_bounds` | 指标定义、分母、边界、单位、聚合口径 |
| `prose_table_figure` | 摘要/正文/结论与表图的一致性，排名、最高/最低、重复显示 |
| `aggregation_unit` | 独立实验单位、重复测量、宏/微平均、配对与嵌套 |
| `provenance_leakage` | 数据来源、划分、选择规则、目标数据参与、重复与近重复 |
| `dispersion_sensitivity` | 异常低方差、区间矛盾、种子敏感、离群影响 |
| `reproducibility` | 代码、版本、种子、协议、产物能否复现 headline 结果 |

审计发现状态：

- `confirmed_internal_error`：已有材料足以证明的内部错误。
- `aggregation_ambiguity`：换一种聚合口径可能成立，但稿件未定义。
- `provenance_gap`：数字、单位、配置或选择规则缺少可追溯来源。
- `suspected_duplication`：疑似重复，尚未证明。
- `unresolved_input_needed`：需要原始数据或作者事实才能分类。
- `not_assessable`：材料不足，不能判定。

## 5. 隔离规则

- 审计是编辑侧通道，不是第四位审稿人。
- 审计结果不反馈给审稿人，不改写冻结报告。
- 审计发现与审稿人共识分开；只有至少两份冻结报告独立命中，才可称为共识。
- 阻断性审计发现必须进入编辑决定理由，不得只放附录。
- 聚合器对阻断性审计返回退出码 `3`，并设置 `decision_blocked: true`；脚本调用方不得继续自动决策。
- 覆盖层标为 `finding` 时必须有对应 `layer` 的发现；标为 `not_assessable` 时必须在 `limitations` 说明材料缺口。
