# 论文知识库工作流

[入口](../skills/research-library/SKILL.md) · [使用说明](../skills/research-library/references/usage.md) · [独立验收](../skills/research-library/references/acceptance.md) · [输入契约](../skills/research-library/references/schema.md) · [调研](../skills/research-library/references/upstreams.md)

知识库连接阅读学习与自主研究。先从可信的原文定位出发，再决定哪些证据可用于新问题。使用者可以只运行本地脚本，也可以在 Obsidian 打开生成的目录，并用 Zotero 管理条目和原件。

## 从空目录开始

Python 3.11 及以上。在仓库根目录安装测试依赖后执行。候选样例完全虚构，演示如何预检、落盘和核查。示例使用仓库内被忽略的 work 目录。真实的私人库应另选位置。

```sh
LIB=skills/research-library
VAULT=work/demo-library
python3 -B "$LIB/scripts/library.py" ingest "$VAULT" "$LIB/assets/candidate.json"
python3 -B "$LIB/scripts/library.py" ingest "$VAULT" "$LIB/assets/candidate.json" --apply
python3 -B "$LIB/scripts/library.py" audit "$VAULT"
python3 -B "$LIB/scripts/library.py" search "$VAULT" "EX01"
```

示例目录中有一条候选记录和零张可引证卡，因此查询返回 insufficient。完整的正反例由 [合成行为测试](../tests/test_library.py) 在临时目录内生成，包含 PDF、实测文件、失败条件、个人笔记、重试和恢复检查。

## 沿同一篇论文补查

跨篇比较时，检索可能只命中一张机制卡，而数值在同篇的结果卡里。这个[示例](../examples/library-recheck/recheck.py)先取至多三张卡，再按论文编号补齐同篇的机制、结果和本地核查卡，每题最多九张。没有命中时返回空材料。问题、证据与复核文件应留在个人目录。

```sh
python3 -B examples/library-recheck/recheck.py "$VAULT" "哪些结果使用了训练期以外的数据？"
```

输出中的批次指纹绑定题目和补查后的证据。按[审阅格式](../skills/research-library/references/retrieval.md)独立判断后，用相同的查询和选项加上 `--review "$REVIEW"` 验证引用归属。换了材料需重新审阅。检索排序和引用完整性检查都需要配合原件复核。

## 从阅读到研究

1. 候选只进入目录。评估相关性、信息增量和可验证性，每项 0 至 2 分。
2. 保留一篇论文前，写出方法、作者结果和本地核查三类卡片。每个核心判断有原文短摘、物理页和定位，结果有独立对照片段。
3. 制作人和审阅人分别交付。先回查数值的方向与范围，再审阅基线、可用时间与适用边界。独立复核至少 9/10，关键错误必须清零。
4. 同一方法页汇合多篇来源，每段明确比较理由、限制和可证伪实验。进入自主研究前将输入、基线、反馈权限和终止条件写入协议。
5. 核心摘录更改后需要重新复核。阅读确认与项目复用分别记录，重复使用同一产物的摘要只计一次。复制、导入和打开文件都不会产生阅读次数。

## 检索、查证与备份

纯 Python 词法检索可离线运行。可选混合检索使用本机 CPU、离线 sentence-transformers 及多语 MiniLM 固定快照。模型目录与版本见 [检索器](../skills/research-library/scripts/retrieve.py)。默认不会从网络拉取模型，也不向远程服务上传资料。

检索分只用于选择证据。让获授权的独立审阅者逐条验证条件与引用。参见[检索验收](../skills/research-library/references/retrieval.md)。未通过缺证测试时不要全自动回答。只有在用户明确同意后才能把资料交给新的外部服务。

[Zotero 交接](../skills/research-library/references/zotero.md) 提供本地准备、回链和只读核验。快照时生成单独的可恢复归档并解包自检。发布前检查 git 文件清单，禁止提交真实论文、个人事件、查询缓存和备份。

历史 v1 基准在本模块加入前已经固定。它仅代表历史版本，评测新库需独立建立题组与审阅。
