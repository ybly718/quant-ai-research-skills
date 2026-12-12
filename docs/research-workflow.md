# 自主研究工作流

`$quant-ai-research` 维护目标和阶段；`$research-experiments` 负责假设、协议、实测和分析；`$research-publication` 负责证据成稿、审阅及归档。

```mermaid
flowchart TD
    Q[Question and falsification] --> P[Freeze protocol and budget]
    P --> B[Establish baseline]
    B --> H[Propose a candidate]
    H --> X[Check and execute]
    X --> M[Deterministic evaluation]
    M --> D[Evidence and budget decision]
    D -->|Continue within protocol| H
    D --> F[Freeze finalists]
    F --> T[Independent final evaluation]
    T --> W[Writing, review and delivery]
```

## 复现争议如何进入实验

先用[仓库反馈核查](../skills/research-literature/references/repository-evidence.md)把讨论、源码和外部报告拆成具体分歧。用[复现与盲审](../skills/research-experiments/references/paired-audit.md)中的例子核对时间、指标和统计分母。可以在仓库根目录试跑 `python3 skills/research-experiments/scripts/audit_reproduction.py --demo`。此命令仅演示合成反例。实际比较另存原始观测、锁定协议和匿名裁决，留出反馈使用后再提的新题另找验证材料。

## 配置

`protocol.json` 使用[阶段契约](../skills/quant-ai-research/references/contracts.md)及[协议规范](../skills/research-experiments/references/protocol.md)。固定问题、反证标准、数据和切分、反馈范围、基线/变体、指标、统计方法、预算及停止规则。

量化配置核对历史股票池、信号可得/成交时间、标签重叠、共同样本、费用与样本外口径。AI配置核对数据版本与污染、输入输出、等预算基线、随机种子及任务/硬件评价条件。跨领域问题同时使用两支[领域核查](../skills/quant-ai-research/references/domain-checks.md)。

候选提出者说明改动与机制；程序执行并计算；预定规则筛选；独立审阅检查设计和解释。指标和协议变化形成新分支，最终测试在候选冻结后开放。

## 已有执行器

```sh
python3 skills/research-experiments/scripts/run_protocol.py \
  /path/to/protocol.json --run-dir /path/to/run
```

除共享字段外，协议包含 `budget.max_executions` 和 `execution.command/cwd/timeout_seconds/inputs/outputs`。脚本本身也计入输入指纹。运行前审查命令和脚本。执行器使用参数数组直接启动子进程，记录失败、限次、超时、不可变结果和协议指纹。

`max_executions` 针对指定run目录。跨候选总预算、候选生成、远程调度和真正的最终测试访问隔离由项目控制器负责；当前发布不包含这些完整运行服务。

## 可执行的合成示例

```sh
python3 examples/bounded-experiment/run_demo.py --work-dir work/demo
```

示例在运行前写入固定协议，通过共享执行器实际执行两资产网格核查，并保留协议、账本、日志、指标和快照。情景是作者编写的训练重放与反向压力，用于验证计算链和反证记录；不代表独立市场留出或论文回测复现。

## 研究交付

保留 `protocol.json`、`runs.jsonl`、原始输出、失败与修复、`results/metrics.json`、`research.md`、`evidence.json`、`review.json` 和唯一复跑入口。分析给出真实分母、效应及不确定性。使用最终测试反馈修改后的研究进入新的探索分支。

## 从已有论文发起实验

先用 [research-library](library-workflow.md) 找到方法页，打开原文和局部核查。标明哪些假设仍需检验，先冻结共同样本、基线、指标和反驳条件。交付后登记真实采用的证据及新产物的摘要。负结果与失败记录同样保留。
