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
| `rootcircuit/tree_regions.py` | 约束区域划分及树搜索的精确分数 |
| `rootcircuit/ranked.py` | 有预算的多树枚举与遗漏概率质量 |
| `rootcircuit/versions.py` | `VersionRecords`、`TreeWeight`、`VersionSummary`、`score_version`、`exact_score` |
| `rootcircuit/paired.py` | `PairedPrediction`、`TreePair`、`PairedReport`、`paired_prediction`、`sample_pairs` |

### 带质量核对的多树搜索

`ranked_trees` 在约束后验中用互斥区域枚举不同生成树，支持限制 MAP 求解次数及读取前缀之外的概率质量。

可运行工作流 `python3 -m examples.workflows ranked_trees`。求解预算截止返回仍未枚举树的分数上界。

### 两版打分配对

`VersionRecords` 按分片收齐一版的原始弧分数记录；分片名、包内次序与分片边界不改变结果，重复投递幂等，同弧不同分数拒绝。记录以精确有理数保留，树分数为各弧记录之和，因此显示为同一浮点整树分数的两棵不同树仍可区分。版本未收齐时树概率查询待定（`None`）；收齐后可按树身份查概率。`VersionSummary.exchange()` 只交换树身份、局部树权重与配分汇总量，原始弧记录留在持有端，支持一棵树的必要弧分散在多个分片以及某弧仅一版允许。

`PairedPrediction` 在两版各自允许的弧上枚举合法树（沿用 32 节点、12 个对数单位分差与枚举预算）。两版都可比时对每个抽样号返回一对树，各版保持自身边缘分布，同树概率为两分布允许的最大值 `sum_T min(P_left(T), P_right(T))`。理论换树率与已领取去重编号的观测换树比例分开报告；重传已领取编号不改变树对与观测分母。任一版无合法树只令该图不可比。固定图、两版输入与种子后，弧分片、回包次序与编号追加顺序不改变逐号结果。

验收：`python3 -m unittest tests.test_paired` 与 `python3 -m examples.paired_workflows all`。单版树概率与理论换树率以按原弧分数核算的穷举参考核对，绝对误差不超过 1e-10。
