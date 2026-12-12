# 阶段契约与证据文件

文件数量随任务变化。下列约定支持完整科研流程；局部任务只产出相应部分。路径以研究目录为基准，原始输入可以引用已有的绝对路径。

## 来源与阅读交接

`evidence.json` 使用 `schema_version: 1`，包含 `paper`、`sources`、`claims`，可选 `artifacts`、`runs`、`protocol` 与 `workflow`。

- `paper`：`title`、`version`、`domain`（quant/ai/quant-ai/theory）、`library_id`（有则保留）。
- 每个 source：唯一 `id`、`kind`（pdf/code/text/result）、`path`、文件 `sha256`、`url` 或 `origin`。PDF 另存实际 `pages`；作者代码另存 `repository` 与固定40位 `commit`。自行编写代码设 `authorship: local`，不冒称作者代码。
- 每个 claim：唯一 `id`、`statement`、`basis`（paper/code/derivation/toy/observed）、`evidence` 数组。数组项包含 `source_id` 和实际定位：PDF用 `page`（1起算文件页）、`label`（印刷页/式/图/表），代码/文字用 `line_start`、`line_end`；结果用 `json_pointer`。同一主张有多种依据时分别列出，不把推导当作作者原话。
- `artifacts`：交付文件的 `path`、`sha256`、`role`。包括 Markdown、PDF、译文、图源等真正交付物；暂存页图不必收入。
- `runs`：实际执行记录数组，或指向 `runs.jsonl` 的文件记录（`path`、`sha256`）；每条实际执行含 `id`、`command`（字符串数组）、`status`、`exit_code`、`log`、`log_sha256`、`kind`（controlled/real_data/author_reproduction）、`outputs`（带文件指纹）。有协议时另存执行时的 `protocol_sha256`。命令记录是数据；校验器从不执行它。

正文引用如 `[P1 p.4 Eq.(6)]`、`[C1 master.py:L85–105]`、`[R1 /shape]`。保持读者能顺着定位找到原文，而非只有主题相关链接。原文摘录与中文解释分别存；引用核验失败时重新读该页。

## 自主研究交接

`protocol.json` 在看结果前固定：问题、假设、反证条件、数据与分期、允许反馈的范围、基线与变体、主指标/方向、统计方法、预算、停止规则、环境与复跑命令。复现级别写清：公式算例、合成前向、受控模拟、公开替代数据、作者数据复现、独立留出评价。指标单位、聚合与比较对象必须可复核。

`runs.jsonl` 逐条追加已发生的尝试（包括失败与负结果），记录协议指纹、输入指纹、父尝试、参数变动、种子、状态、用量、日志与结果路径。未来要做的实验放协议中，不预填成运行日志。`results/metrics.json` 保存程序输出；叙述从该输出回查。

`research.md` 回答：哪一个问题已由什么结果回答、对应条件、主结果与替代解释、下一步决定。论文成绩与本次实测分列。使用测试反馈改进后的结果归入探索分支，新的独立测试另取未用于决策的材料。

`review.json` 保存内容审阅者/审阅范围、实际问题、对应证据、修订与复查结果。自动结构校验和科学审阅独立记录。模型自评分不充当独立实验或外部审稿。

## 工作流状态

`workflow.json`：`objective`、`scope`、`current_stage`、`stages`。每个 stage 包含 `id`、`status`、`depends_on`、`artifacts` 与 `decision`。可用阶段 id：discovery、reading、protocol、baseline、experiment、analysis、writing、review、release；明确任务范围外的阶段可 `not_requested`，不能伪造完成。

完成阶段必须有至少一份非空且指纹匹配的实际产物。依赖未完成不得提前完成下游；发现依赖错误后回到最早受影响阶段，保留原结果。文献阅读本身可以在 reading/review/release 结束；全流程研究继续到 writing/review/release。

## 校验的实际含义

`check_evidence.py` 以原始文件核对 hash、PDF 页数/页范围、代码行范围与固定版本字段、结果定位、交付和运行记录。它能发现输入被替换、定位越界、结果文件丢失、日志宣称完成但进程失败等问题。它不会判断某个公式正确、论文图读得准确、结论是否由比较设计支持；这些由正文、受控核查与独立审阅证明。
