# 有向生成树结构预测

读取有向弧分数与根，收缩最优入弧形成的环并恢复整树，计算全体合法树的配分函数与弧边缘概率。

## 行为契约

每个非根节点必须恰有一条入弧且可由根到达。最大分树与指数权重下的概率分布分别求解。弧过滤在可达检查和配分之前应用。

## 计算流程

收缩与展开有向环、矩阵树配分及边缘、强制弧和禁止弧的全树影响。

`examples/workflows.py` 提供完整输入、公开入口调用和预期结果。每项演示覆盖正常和失败或预算边界。

## 源码职责

| 模块 | 定义 |
| --- | --- |
| `rootcircuit/arc.py` | `Arc` |
| `rootcircuit/graph.py` | `ArcGraph`、`graph` |
| `rootcircuit/masks.py` | `ArcMask`、`restrict` |
| `rootcircuit/reachability.py` | `reachable` |
| `rootcircuit/feasible.py` | `Feasible`、`feasibility` |
| `rootcircuit/problem.py` | `require_feasible` |
| `rootcircuit/indirect.py` | `WorkingArc`、`working` |
| `rootcircuit/incoming.py` | `best_incoming` |
| `rootcircuit/cycles.py` | `first_cycle` |
| `rootcircuit/contraction.py` | `contract` |
| `rootcircuit/expansion.py` | `expand` |
| `rootcircuit/edmonds.py` | `edmonds` |
| `rootcircuit/tree.py` | `Tree`、`tree` |
| `rootcircuit/decoder.py` | `decode` |
| `rootcircuit/validation.py` | `valid_tree` |
| `rootcircuit/enumeration.py` | `enumerate_trees` |
| `rootcircuit/arcweights.py` | `weights` |
| `rootcircuit/laplacian.py` | `laplacian` |
| `rootcircuit/elimination.py` | `det_inverse` |
| `rootcircuit/marginals.py` | `arc_marginals` |
| `rootcircuit/partition.py` | `Distribution`、`partition` |
| `rootcircuit/oracle.py` | `enumerate_distribution` |
| `rootcircuit/entropy.py` | `entropy` |
| `rootcircuit/forcing.py` | `arc_regret` |
| `rootcircuit/contrast.py` | `compare_masks` |
| `rootcircuit/balanced.py` | `marginal_balance` |
| `rootcircuit/evaluation.py` | `edge_accuracy` |
| `rootcircuit/consensus.py` | `consensus` |
| `rootcircuit/root_partition.py` | `root_partitions` |
| `rootcircuit/removal.py` | `removal_losses` |
