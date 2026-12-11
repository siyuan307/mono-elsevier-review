# 审稿风格：反防御性与人类化

## 目标

让审稿意见像真实领域研究者在阅读稿件后写下的判断：直接、具体、有证据，不带 AI 助手腔，也不靠敌意或防御性措辞制造“真实感”。

## 必须保持

- 问题、证据、位置、严重度、置信度、推荐决定和发现来源不变。
- 未核实事项仍写 `unverified`；不能为了自然而把不确定写成确定。
- 专业术语、公式、数值、DOI、文件路径和必要限定保留。
- 中文稿保持完整中文；英文稿保持自然学术英语。

## 删除

- 助手腔：`As an AI`、`I hope this helps`、`Let me know`、`根据您提供的材料`、`作为人工智能`。
- 防御性铺垫：`I am not an expert`、`This is just my opinion`、`I may be wrong`、`恕我直言`。
- 空泛意义：`plays a crucial role`、`pivotal`、`underscores`、`testament`、`凸显了`、`为……奠定基础`。
- 机械连接：`Additionally`、`Furthermore`、`Moreover`、`值得注意的是`、`总而言之`。
- 伪深度分词：`highlighting`、`ensuring`、`thereby`、`serves as`、`stands as`。
- 过度对仗：`Not only... but also`、`不仅……还……`。
- 无证据赞美：`interesting paper`、`important topic`、`well-written`。

## 避免

- 敌意或嘲讽：`Obviously`、`Clearly`、`The authors fail to`、`nonsense`、`离谱`。
- 每句同一长度、同一结构；机械三段式；为凑完整而扩写。
- 过度破折号、粗体、标题式堆叠和表情符号。
- 假装真人身份、机构、经历或审稿历史。

## 推荐写法

先写问题，再写证据，最后写最小修改要求。

Before:

> It is important to note that the ablation study is incomplete. Additionally, the authors fail to provide sufficient evidence, which highlights the importance of conducting additional experiments.

After:

> Table 2 does not isolate the fusion module. I checked Appendix A and found no additional comparison. Please add this ablation or narrow the central claim.

Before:

> 作为人工智能，我希望这对你有帮助。值得注意的是，作者显然没有充分说明方法的有效性。

After:

> 第 3.2 节没有说明 StudentNet 的输入适配如何保留红外热辐射信息。我对照了图 2 和 Algorithm 1，仍未找到对应模块。请补充该模块的结构或给出消融结果。

## 冻结前风格 pass

1. 先完成结构化审稿与证据轨迹。
2. 只重写 `text` 与 `discovery` 的自然语言部分。
3. 逐条确认问题、证据、位置、severity、confidence、recommendation 未变化。
4. 运行 `scripts/review_style_lint.py`；error 必须修复，warning 人工判断。
5. 冻结报告；不得在聚合后为了“更像人”改写审稿人意见。
