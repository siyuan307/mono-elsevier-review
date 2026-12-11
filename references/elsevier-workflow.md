# Elsevier 编辑部流程与决定规则（经验参考）

> 本文件整理 Editorial Manager 常见流程与社区经验，不是 Elsevier 官方政策。所有数字均为经验值，可按目标期刊实际规则覆盖。

## 1. 流程总览

1. 投稿：作者经 Editorial Manager 提交稿件、cover letter、作者信息
2. 技术审查 Technical Check：完整性、格式、查重、伦理/数据声明、图表规范；优先跑 `scripts/preflight_desk.py` → 不合格退回作者（Return to Author）
3. 编辑初审 With Editor：先核对官方 Aims & Scope，再评 scope、新颖性、完整性 → Desk Decision（Desk Reject / Return to Author / Send for Review）。**初筛完成即向用户报告；Send for Review 必须询问是否进入审稿人审稿，Desk Reject 也必须显式询问是否覆盖初筛结论继续外审；只有用户明确确认后才进入第 4 步，不得自动送审。**
4. 邀请审稿人：并行邀请，拒审则补聘；非顶刊首轮最少 3 份完成报告，顶刊（L4/L5 或 JIF ≥ 8）至少 5 份，Guide 明确更高则从 Guide；决定级冲突加 R_adj；双盲期刊隐去作者信息。审稿人从同领域同水平池随机抽取，水平按 JIF 校准，不按分区配人（见 `reviewer-pool.md`）。
5. 审稿返回：编辑可催审、换人
6. 编辑决定：Accept / Minor Revision / Major Revision / Reject and Resubmit / Reject
7. 修回 → 再审 → 终审
8. 接收 → 生产（proof、版权/APC 等，不属本 skill 模拟范围）

术语：Desk Screening 的产出是 Desk Decision（Desk Reject / Return to Author / Send for Review）；Elsevier 语境中的 First Decision / Initial Decision 通常指外审后的第一轮决定。Scope 不符可单独 Desk Reject，scope 符合不保证送审。技术预检、Scope 核验、学术初筛与 Desk Decision 的完整分工见 `desk-screening.md`。

## 2. 初筛档位（经验值，非官方）

> 仅用于 Desk Screening，不用于外审配人。审稿人水平按 JIF 校准，见 `reviewer-pool.md`。

| 分区 | 初筛倾向 | 常见处理 |
|---|---|---|
| 一区 / 顶刊 | 严 | scope 或新颖性不足直接拒；已核实身份/贡献矛盾或诚信问题可直拒；纯格式问题退回；缺声明/缺文件只提醒，不直拒；语言差可能直接拒 |
| 二区 | 中偏严 | 新颖性弱或实验不完整倾向拒 |
| 三区 | 中 | 主要看 scope 与技术完整性，写作问题多给退回或大修机会 |
| 四区 | 宽容 | 只要不跑题、无明显硬伤，多半送外审 |

同档位下，Review 型稿件对覆盖面和文献完整性要求更高。

**硬性限额不分分区**：页数、参考文献、摘要词数、标题字符、关键词数量、highlights 条数/字符等 Guide 明确限额一旦超标，任何分区都直接 `Desk Reject`（`hard_limit`），不因“可修复”退回作者；分区只影响 scope/novelty/语言等非限额判断的宽严。

Scope 核验是初筛第一步，必须引用官方 Aims & Scope；矩阵与证据标准见 `scope-screening.md`。

## 3. 决定矩阵（经验值）

首轮：

| 意见组合 | 常见决定 |
|---|---|
| 全部 Accept，且无 major/fatal | Accept（极罕见；编辑仍需确认无遗漏） |
| 2 份 Accept + 1 份 Minor | Minor Revision（不给 Accept） |
| ≥2 份 Minor，无 Major/Reject | Minor Revision |
| 1 份 Major + 2 份 Minor | Major Revision（编辑可裁量为 Minor） |
| ≥2 份 Major，无 Reject | Major Revision |
| 1 份 Reject + 其余 Major | 多为 Reject；若 Reject 方 confidence 低且密评支持，可给 Major |
| ≥2 份 Reject | Reject |
| 单人 fatal 缺陷 + 其他 Accept/Minor | 先 R_adj；R_adj 支持 fatal 则 Reject，否则按证据降为 Major |

`Reject and Resubmit` 在 Elsevier 流程中用于“仍有潜力、但决定性问题无法在 1 个月大修窗口内完成”的稿件：作者需按新稿重新投稿。它不用于 ≤1 个月的有界大修；那类稿件给 `Major Revision`。审稿人意见冲突时，先走 Stage 3.5 的 R_adj/编辑裁决，不要用平均分强行落到某一档。首轮 Accept 极少，不能因为“平均分高”自动给 Accept；Accept 后流程结束，不进入修回/再审。

上表是 3 人示例。n 人（含顶刊 5 人）时按多数阈值：Accept 必须全票且无 major/fatal；Reject 需多数 Reject 或强证据 fatal；Major 需存在 major issue 或多数 Major；Minor 需多数 Minor 且无 major/fatal。没有明确多数时先 R_adj。

再审（第 2 轮）：

| 情形 | 常见决定 |
|---|---|
| 意见全部落实、修改合理 | Accept 或 Minor Revision |
| 核心问题未解决但方向可救 | Major Revision（少见）或 Reject |
| 发现新的致命问题 | Reject |
| 回应敷衍、漏条、答非所问 | Reject 或 Major Revision |

编辑权重：按问题级证据、严重度与 confidence 综合；不做平均分或简单多数。一个 fatal 缺陷有强证据时，可压过多数 Accept。密评与作者回应态度也计入。

### 3.1 问题级聚合（外审）

- 先读 `03_round1/aggregation/contradiction_report.json`。
- 事实冲突（缺失 vs 已有）由编辑查原文，不追加审稿人。
- 推荐无明确多数（如 1:1:1）、致命缺陷 vs 接受/小修、关键问题 1:1，按 `reviewer-protocol.md` 追加同池同 level 的 R_adj。
- 决定邮件保留各 Reviewer 分节原文，不按主题合并改写；编辑只写总评与决定，内部保留 dissent。

## 4. 期限经验值

| 环节 | 常见周期 |
|---|---|
| 编辑初筛 | 几天 – 2 周 |
| 首轮外审 | 4 – 12 周（常见 6 – 8 周） |
| Major Revision 修改窗口 | **30 天（Elsevier 实际）**；AI/编辑估算 >30 天 -> `Reject and Resubmit` |
| Minor Revision 修改窗口 | 30 天 |
| 再审 | 2 – 4 周 |
| 终审到接收 | 1 – 3 周 |

模拟时按上表填日期，期刊有明确规定的以期刊为准。

## 5. 决定邮件规范（外审后）

> Desk Reject 的邮件骨架按 `output-templates.md` B（sample-derived）；送审通知按 `output-templates.md` B2（sample-derived）；本节适用于外审后的完整决定邮件。

结构（英文正式邮件）：

1. 稿件编号、标题、期刊全名
2. 称呼（Dear [Author]）
3. 决定句：Accept / Minor Revision / Major Revision / Reject and Resubmit / Reject
4. 编辑总评（2–4 句，概括核心问题与机会）
5. `Reviewers' comments:` 后按 **Reviewer #N** 分节保留每位审稿人的意见原文：不按主题合并、不改写、不删条；密评不写入
6. 可选 Associate Editor Metareview、登录说明、防诈骗提示
7. 结尾与署名（"Handling Editor (simulated)"）

默认按用户语言输出；只有明确要求双语时，EN/ZH 的 Reviewer 顺序、编号、条数才需逐项一致。每位审稿人只生成一份报告，合并 major/minor 意见并包含发现来源；决定邮件与单人报告分别放入 `deliverables/独立审稿/md格式` 与 `word格式`。

## 6. Response Letter 规范

- 抬头：稿件编号、标题、致编辑
- 开头：感谢 + 总体说明修改幅度
- 逐条三段式：引用原意见 → Response → Changes made（章节/页码/行号/图表）
- 不采纳的意见：给理由与替代方案，态度克制
- 结尾：再次感谢，列出修改稿与标注文件
- 禁止：漏条、合并多条只回一句、把密评写进回信、虚构未做的实验

## 7. 匿名与保密

- 单盲：审稿人知道作者，作者不知道审稿人
- 双盲：双方互不知；审稿意见不得出现作者姓名、单位、基金号
- `Confidential comments to editor` 只给编辑，不进入决定邮件正文与 response letter
- 模拟时审稿人用 Reviewer 1/2/3 编号，编辑用 "Handling Editor (simulated)"
