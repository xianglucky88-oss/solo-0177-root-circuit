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

通过 `import rootcircuit` 使用库。公开入口为 `marginal_balance`、`consensus`、`compare_masks`、`decode`、`entropy`、`enumerate_trees`、`edge_accuracy`、`feasibility`、`arc_regret`、`graph`、`ArcMask`、`enumerate_distribution`、`partition`、`removal_losses`、`root_partitions`、`valid_tree`。

`ranked_trees` 在约束后验中用互斥区域枚举不同生成树，支持限制 MAP 求解次数及读取前缀之外的概率质量。

| 演示 | 场景 | 正常行为 | 边界行为 |
| --- | --- | --- | --- |
| `decode` | 有环贪心候选的整树解码 | 收缩入弧环并恢复全局最高分可达树 | 根不可达时拒绝解码 |
| `forced` | 锁定入弧的可行性 | 强制替代入弧后解码树有效且返回损失 | 互锁成环报告断开 |
| `matrix` | 矩阵树配分和枚举校对 | 分区与全部边缘概率符合小图穷举 | 超过 32 节点上限拒绝概率求解；同一节点候选分差很大时仍给出合法树的概率（极弱候选按双精度舍入为零） |
| `conditioned` | 被禁弧与边缘概率归一 | 强制边缘为一且每非根入弧质量为一 | 同弧既强制又禁止时拒绝 |
| `contrast` | 约束前后的全局质量变化 | 禁止根弧后质量下降且整树重组 | 移除全部出根弧触发断开 |
| `consensus` | 以期望正确弧数选择整树 | 返回全树约束下期望正确数最优解 | 强制入弧形成断开的环时拒绝 |
| `sensitivity` | 逐条移除已选弧 | 识别无法替代的必经根边与可替代边 | 错误弧标识被拒绝 |
| `root` | 同一弧表的多根配分 | 等权完全有向图各根配分相同 | 存在不可达根时明确失败 |
| `accuracy` | 有约束结构的边准确率 | 同一目标集合比较改变的入弧 | 目标节点集合不一致时拒绝对比 |
| `entropy` | 单树分布与不确定性 | 唯一合法树的熵严格接近零 | 枚举工作量不足时拒绝 |
| `ranked_trees` | 带质量核对的多树搜索 | 在整树分数顺序下列出前缀及其遗漏质量 | 求解预算截止返回仍未枚举树的分数上界 |

运行单项时把 `all` 换为表中的演示名。输入约束及模块职责见 [PROJECT_SPEC.md](PROJECT_SPEC.md)。
