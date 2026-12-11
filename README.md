# solo-0177-root-circuit

有向生成树结构预测。读取有向弧分数与根，收缩最优入弧形成的环并恢复整树，计算全体合法树的配分函数与弧边缘概率。

## 运行

使用 Python 3.11.2，依赖 Python 标准库。在仓库根目录运行：

```sh
python3 --version
python3 -m compileall -q rootcircuit examples
python3 -m examples.workflows all
```

也可在精确版本的容器里运行：

```sh
docker run --rm --network none -v "$PWD:/work:ro" -w /work docker.m.daocloud.io/library/python:3.11.2-slim-bullseye python -m examples.workflows all
```

通过 `import rootcircuit` 使用库。公开入口为 `marginal_balance`、`consensus`、`compare_masks`、`decode`、`entropy`、`enumerate_trees`、`edge_accuracy`、`feasibility`、`arc_regret`、`graph`、`ArcMask`、`enumerate_distribution`、`partition`、`removal_losses`、`root_partitions`、`valid_tree`、`VersionRecords`、`VersionSummary`、`score_version`、`paired_prediction`、`PairedPrediction`、`sample_pairs`。

`ranked_trees` 在约束后验中用互斥区域枚举不同生成树，支持限制 MAP 求解次数及读取前缀之外的概率质量。

## 两版打分配对

同一批固定根有向图换了打分版本后，`paired_prediction` 在两版各自允许的弧上做配对预测：

```python
from rootcircuit import paired_prediction, sample_pairs

predictor = paired_prediction((4, 0), old_records, new_records, seed=17)
predictor.status                  # 'comparable' / 'pending' / 'incomparable'
predictor.same_tree_probability   # 最大化后的同树概率
predictor.theoretical_switch_rate # 理论换树率（两版边缘分布决定）
predictor.left_probability(tree_signature)
batch = sample_pairs(predictor, [5, 1, 2, 3])
batch.pairs, batch.report         # 一对树；理论率与实际率分开
```

- 原始弧分数记录留在持有端（`VersionRecords`）。纪录可以是 `int`、`float`、`Decimal`、`Fraction` 或十进制字符串；树分数按收到的各弧数值之精确和计算，所以显示成同一浮点整树分数的两棵树仍可区分。
- 弧分片通过 `add(shard, records)` 到达，分片名、包内顺序、分片边界与编号追加顺序都不影响与集中读取一致的逐号结果；同一记录重传幂等，同弧不同分数拒绝。
- 版本未收齐时状态为 `pending`，树概率查询返回 `None`；某一版收齐后即可按树身份查概率。任一版没有合法树只把该图标为 `incomparable`，不影响其他图。
- 两版都可比时，每个抽样号返回一对树：每版保持自己的边缘分布，同树概率达到 `sum_T min(P_left(T), P_right(T))`，即两分布允许的最大值。
- 已领取的编号重传返回同一对树，观测分母只计已交付的去重编号；理论换树率与观测换树比例分开报告。
- 单版树概率沿用单版概率查询的节点上限（32）、每目标 12 个对数单位的分差上限与枚举预算。`VersionSummary.exchange()` 允许持有端只交换树身份、局部权重与汇总量而不交出原始弧记录。

| 演示 | 场景 | 正常行为 | 边界行为 |
| --- | --- | --- | --- |
| `decode` | 有环贪心候选的整树解码 | 收缩入弧环并恢复全局最高分可达树 | 根不可达时拒绝解码 |
| `forced` | 锁定入弧的可行性 | 强制替代入弧后解码树有效且返回损失 | 互锁成环报告断开 |
| `matrix` | 矩阵树配分和枚举校对 | 分区与全部边缘概率符合小图穷举 | 超出支持分数跨度拒绝概率求解 |
| `conditioned` | 被禁弧与边缘概率归一 | 强制边缘为一且每非根入弧质量为一 | 同弧既强制又禁止时拒绝 |
| `contrast` | 约束前后的全局质量变化 | 禁止根弧后质量下降且整树重组 | 移除全部出根弧触发断开 |
| `consensus` | 以期望正确弧数选择整树 | 返回全树约束下期望正确数最优解 | 强制入弧形成断开的环时拒绝 |
| `sensitivity` | 逐条移除已选弧 | 识别无法替代的必经根边与可替代边 | 错误弧标识被拒绝 |
| `root` | 同一弧表的多根配分 | 等权完全有向图各根配分相同 | 存在不可达根时明确失败 |
| `accuracy` | 有约束结构的边准确率 | 同一目标集合比较改变的入弧 | 目标节点集合不一致时拒绝对比 |
| `entropy` | 单树分布与不确定性 | 唯一合法树的熵严格接近零 | 枚举工作量不足时拒绝 |
| `ranked_trees` | 带质量核对的多树搜索 | 在整树分数顺序下列出前缀及其遗漏质量 | 求解预算截止返回仍未枚举树的分数上界 |
| `paired` | 两版打分配对预测 | 逐号返回一对树并分开报告理论/观测换树率 | 未收齐待定、无合法树不可比 |

运行单项时把 `all` 换为表中的演示名。配对预测的验收演示在 `python3 -m examples.paired_workflows all`，对应检查在 `python3 -m unittest tests.test_paired`。输入约束及模块职责见 [PROJECT_SPEC.md](PROJECT_SPEC.md)。
