# 论文知识库的设计依据

先确定研究者要做的决策，再选择存放位置。Zotero 负责条目、原文和批注。Obsidian 负责问题、证据与研究决策。机器读取结构化记录，每次输出都要能返回原始位置。

## 入口文件怎样变成交付要求

1. 接收一篇论文时，先辨认版本与使用场景。保存来源、原文摘要值和保留理由。
2. 精读时分开写作者方法、作者结果与本地核查。每项都要能重查，原文有冲突就并列展示。
3. 整理时从共同问题建立方法页。每种连接写出比较理由和失效边界。
4. 调用时从问题定位卡片。条件不吻合就列出所缺证据。自己的实验和对照返回原来的问题页。
5. 验收时先回查 PDF 和原始测量，再核对独立审阅，最后用冻结题检测能否找回证据。

## GitHub 调研口径

2026-12-12 的快照使用 GitHub 仓库检索，关键词覆盖 Obsidian、Zotero、LLM wiki、knowledge base、knowledge skills 和 RAG 评测等。8 组查询按星标降序，每组取至多 20 个未归档、超过 300 星的项目。合并后 115 个不同仓库，选取其中 20 个并补查 3 个相关项目。入选依据包括与论文库的关系和可查的工作流实现。星标用于筛选关注度，表中结论来自入口文件或源码。这是有范围的样本。

其中 15 个项目提供了所选的 52 个 SKILL.md 路径，按 Git blob 去重后为 51 份。其余项目以源码或命令文档参与分析。表内链接定位到当时核对的提交。只采用设计思路，无需执行第三方指令或安装全部工具。

| 固定版本的参考文件 | 当时星标 | 入口数 | 借鉴的做法 | 本库采用的规则 |
| --- | ---: | ---: | --- | --- |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify/blob/464e551a0dea57f821965c5b2085ab0aa99dfc53/skills/graphify/SKILL.md) | 160,056 | 1 | 明确区分原文直接关系和推断关系 | 把跨论文联系放进方法页，写清哪个判断来自比较，保留原件。 |
| [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills/blob/9c9560a870fd490b0e1a847f2c8401a50e2d931d/plugins/obsidian/skills/obsidian-bases/SKILL.md) | 58,252 | 7 | 原生 Markdown、属性、Bases 与内部链接 | 以可离线打开的笔记与可筛选表格保存工作成果。 |
| [volcengine/OpenViking](https://github.com/volcengine/OpenViking/blob/435740bffe4c27b4a76979998ab3002d1047f475/agent-plugins/skills/openviking-memory/SKILL.md) | 43,574 | 3 | 资源、经验和用户记忆分开管理 | 只接受有明确来源的阅读确认与真实项目复用记录。 |
| [HKUDS/LightRAG](https://github.com/HKUDS/LightRAG/blob/40a1c074acbe17edfc52d0ca223b48791a8d424d/lightrag/chunk_schema.py) | 41,127 | 0 | 切片和来源标识独立于长文摘要 | 每张卡片保留版本、文件指纹与可定位的文内证据。 |
| [virgiliojr94/book-to-skill](https://github.com/virgiliojr94/book-to-skill/blob/9b81bceb3ea9637e1aaadc600957753a462c0054/SKILL.md) | 40,236 | 1 | 把长篇材料中的程序性知识提炼成可执行步骤 | 把可迁移方法改写为一个可验证操作和一个失败条件。 |
| [tobi/qmd](https://github.com/tobi/qmd/blob/335195b753096a232a6a0171ec9c1e11f0d51719/skills/qmd/SKILL.md) | 32,004 | 1 | 关键词与语义检索，返回可继续展开的片段 | 保留词法基线，离线向量补充同义词召回，命中后回到原页。 |
| [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki/blob/e08cfce65aad8b76b13546a081c1a8d4422b70c3/src/lib/ingest-commit-coordinator.ts) | 22,220 | 0 | 按内容摘要判定变动、有序提交、结构检查 | 批次先暂存再替换，内容变化使旧审阅失效，修改过的笔记先保护。 |
| [AgriciDaniel/claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian/blob/c4caf861f34bb53a6ee427b3722775e9a6122334/skills/wiki-lint/SKILL.md) | 17,108 | 15 | 摄入、检索与只读巡检分开 | 写入与验收分离，独立检查断链、重复和缺证。 |
| [ConardLi/garden-skills](https://github.com/ConardLi/garden-skills/blob/9830193567905aa7102716c6b38c0702949c974d/skills/kb-retriever/SKILL.md) | 16,609 | 1 | 先把 PDF 变成可搜索内容 | 全文负责核对，候选摘要不进可引用索引。 |
| [vibrantlabsai/ragas](https://github.com/vibrantlabsai/ragas/blob/8c63f10d500c44efbf24fdb9e2920de2104c321c/src/ragas/metrics/collections/faithfulness/metric.py) | 16,592 | 0 | 上下文精度、召回与生成忠实度分别评估 | 检索、证据是否支持结论、最终答案分开计分。 |
| [windingwind/zotero-better-notes](https://github.com/windingwind/zotero-better-notes/blob/86be496b7530b5fc612bb75be4947d4251d4a7df/src/extras/syncDiff.ts) | 8,526 | 0 | 批注、笔记及同步差异处理 | 划分系统维护区与手写区，遇到冲突停止覆盖。 |
| [retorquere/zotero-better-bibtex](https://github.com/retorquere/zotero-better-bibtex/blob/82778242d4abd2a6c9fc9c2a1bd91552de342882/content/key-manager.ts) | 7,364 | 0 | 引用键管理与消歧 | 库内记录用稳定 ID，身份碰撞同时查 DOI、预印本号、题名和文件摘要。 |
| [54yyyu/zotero-mcp](https://github.com/54yyyu/zotero-mcp/blob/9c67ea98631ccecb9090d048a8f91cbb1d6382b6/docs/skills/annotate-paper/SKILL.md) | 6,395 | 2 | 书目检索与文内批注 | 书目键与附件键分开，后者用于打开物理页。 |
| [NVIDIA/skills](https://github.com/NVIDIA/skills/blob/77df7e6e2c3d0183984e589eec71739a415a0f66/skills/rag-eval/SKILL.md) | 4,436 | 3 | 评测题、语料和检索流程分别配置 | 独立保存题集哈希及首轮结果，保留版本间差异。 |
| [SamurAIGPT/llm-wiki-agent](https://github.com/SamurAIGPT/llm-wiki-agent/blob/be96e454e30e7704c05e8fd4a25396ac93eec91a/tools/lint.py) | 3,792 | 0 | 摄入后执行结构检查 | 从首页核对可达性、丢失的目标及没有依据的跨篇关系。 |
| [axtonliu/axton-obsidian-visual-skills](https://github.com/axtonliu/axton-obsidian-visual-skills/blob/1265976d9746a84858b4b7b42fb86a215aa93de9/obsidian-canvas-creator/SKILL.md) | 3,700 | 3 | 图形表达的分组与连接规则 | 导航按研究问题组织，链接说明比较依据。 |
| [Astro-Han/karpathy-llm-wiki](https://github.com/Astro-Han/karpathy-llm-wiki/blob/eafcc77001e496cc43499e4923b663aec722c813/SKILL.md) | 2,911 | 1 | 固定原始输入，迭代知识页 | 保留原始 PDF、检查输入和结果，允许解释随证据修订。 |
| [sdyckjq-lab/llm-wiki-skill](https://github.com/sdyckjq-lab/llm-wiki-skill/blob/87ef029732a3175e65e9e6d77403e44892f9c045/SKILL.md) | 2,623 | 2 | 增量建设维基、记录变更 | 升级文献必须指定 ID 并保留旧版证据。 |
| [community-archive/obsidian-zotero-integration](https://github.com/community-archive/obsidian-zotero-integration/blob/2043211d87ff2ca5db31bf587b5024eac9f49171/src/bbt/extractAnnotations.ts) | 1,797 | 0 | 从文献对象导出书目信息和批注 | 核对元数据、附件、批注与本地笔记指向同一篇。 |
| [917Dhj/DeepPaperNote](https://github.com/917Dhj/DeepPaperNote/blob/8c20006314d68890e79098394183fc164870c05f/skills/research-memory/SKILL.md) | 1,554 | 4 | 研究记忆与知识整理有各自的入口 | 用户亲自读过、系统已精读、真实项目复用分别记账。 |
| [amazon-science/RAGChecker](https://github.com/amazon-science/RAGChecker/blob/6091f08c00e676e87a970f2aeb4a23a484746348/ragchecker/computation.py) | 1,144 | 0 | 拆分检索错误与生成错误，按具体主张查证 | 分开记录错论文、错卡片、条件错配、证据不足和错误归因。 |
| [cheneternity/Zotero-Analytical-Workflow-Skills](https://github.com/cheneternity/Zotero-Analytical-Workflow-Skills/blob/6b3202cfb74b9221c3b8048b1dab99e0a294a496/skills/research-vault-ingest-orchestrator/SKILL.md) | 751 | 7 | 区分文献主记录、原文、专题与知识维护 | 统一标识上挂录入审批、定位、用途和变更记录。 |
| [ConardLi/rag-skill](https://github.com/ConardLi/rag-skill/blob/e759a1de84debbc02726ee61946522c830da24c1/.agent/skills/rag-skill/SKILL.md) | 727 | 1 | 检索匹配内容后展开上下文 | 保留语句周围的样本、切分和基线信息，查证后才可引用。 |

## 从摘录到引用

[Obsidian 的知识卡片案例](https://www.douyin.com/video/7703866942318284072) 中，Xuan子在约 01:11–02:45 讲解保留来源、按主题拆分，03:07–03:45 说明跨来源通过枢纽卡片连接，04:32–05:05 演示从问题返回原文，05:17–05:49 说明人工验收。这里将同源笔记连接到原文，把跨篇比较集中在方法页。文件在同一个目录不会自动产生知识关系。

[RAGChecker](https://arxiv.org/abs/2408.08067) 将检索和生成分开诊断。[ALCE](https://arxiv.org/abs/2305.14627) 关注引用是否正确且覆盖答案。这里分别评估物理页证据、原始数值、检索命中和逐项归因。结构检查与检索测试的通过率都不能替代生成答案的事实核对。
