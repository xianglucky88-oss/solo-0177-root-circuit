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
| `rootcircuit/numeric.py` | `log1p_exact`、`ln_determinant` |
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
| `rootcircuit/tree_regions.py` | 约束区域划分及树搜索的精确分数 |
| `rootcircuit/ranked.py` | 有预算的多树枚举与遗漏概率质量 |

### 带质量核对的多树搜索

`ranked_trees` 在约束后验中用互斥区域枚举不同生成树，支持限制 MAP 求解次数及读取前缀之外的概率质量。剩余质量由配分函数在高精度下直接求得，弱到无法与零区分的微小量仍按现有返回精度保留；`mass_exhausted` 区分已列完全部合法树与仍有合法树但剩余质量显示为零两种情况。

可运行工作流 `python3 -m examples.workflows ranked_trees`。求解预算截止返回仍未枚举树的分数上界。

### 宽分数跨度下的配分与边缘

弧权重按目标节点局部平移，支持最多 32 个节点、弧分数绝对值不超过 100 万的合法输入。矩阵树求解在宽指数范围的高精度上下文中进行，并在出现退化主元时自动提升精度；对数配分经精确 log1p 保留弱树的微小贡献。无合法树时仍由可行性检查拒绝。
