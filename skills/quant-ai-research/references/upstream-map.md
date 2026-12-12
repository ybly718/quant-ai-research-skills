# 全链条的方法来源与采用决策

核查日期：2026-12-12，Asia/Shanghai。以下是源码机制映射，运行质量由案例验收另证。本套独立编写指令与辅助脚本，不复制上游提示词、应用源码或整套依赖。固定版本与 blob 指纹见 [sources.lock.json](sources.lock.json)。

八仓目录已完整枚举，共发现369份 `SKILL.md`：K-Dense 177、Orchestra 98、DeepTutor 94，其余五仓是应用源码而非独立SKILL文件。逐项路径、blob、阶段导航与是否已精读源码见 [skill-inventory.json](skill-inventory.json)。目录标签由名称/目录分流，未精读的领域插件不声称完成能力审计；真正采用的机制另外逐项核查。

## 本项目的两条方法论

**阅读学习。** 解释论文问题与机制，核对作者实际代码，形成完整中文译文，并附完整原文PDF。输入输出、维度、代码补充公式和论文/实现差异需要实际核对。`paper-study-pdf`提供合订排版和原文附录核验。

**知识迁移。** 理解数据流→核对作者代码→独立实现→受控改进。每阶段留下可检查产物。

**自主科研。** 固定问题与协议→模型提出假设→确定性工具测量→预定规则筛选→研究状态组织下一轮。保留失败与负结果，隔离最终测试，以相同指纹恢复已有运行。候选数、股票池、设备预算与具体UI由各研究项目配置。

两条方法论由项目维护者的研究实践整理。全链条覆盖选题、文献、精读、假设、基线、实验、分析、写作、审阅与归档；每次任务仍按实际范围执行。

## 八个主候选如何进入各环节

| 仓库与固定 commit | 关键源码与明确机制 | 本套采用 | 修订或不带入 |
| --- | --- | --- | --- |
| K-Dense Scientific Agent Skills `06ce43d` | [paper-lookup](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/paper-lookup/SKILL.md) 18类学术 API、响应形状验证、查询溯源；[literature-review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/literature-review/SKILL.md) 筛选、版本关系、DOI核验与主题综合 | literature：查询日志、身份与版本核准、证据矩阵、引文追踪 | 按量化/AI选择数据库；补SSRN/NBER/RePEc及会议/作者站点；不整装生医库，不把DOI存在当论断成立 |
| Orchestra AI Research Skills `773a529` | [ARA compiler](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/22-agent-native-research-artifact/compiler/SKILL.md) 组织主张、方法、配置、证据和研究关系；[reviewer](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/22-agent-native-research-artifact/rigor-reviewer/SKILL.md) 仅读产物的六维语义审阅 | 全链：主张→原文→代码→实验，原始表图与派生比较分开；publication：论证一致性审阅 | 不硬套≥5概念、≥3实验、≥8图节点；不把stub/实验计划算成实测，不把语义评分替代实际运行 |
| Future-House PaperQA `c692d0d` | [docs.py](https://github.com/Future-House/paper-qa/blob/c692d0dfeac4a0296599f7fe21a253a58b7ac12a/src/paperqa/docs.py) 解析、索引与检索；[tools.py](https://github.com/Future-House/paper-qa/blob/c692d0dfeac4a0296599f7fe21a253a58b7ac12a/src/paperqa/agents/tools.py) Search→GatherEvidence→GenerateAnswer | literature/study：问题驱动找证据，答案逐项回到片段与全文位置，多篇按统一问题比较 | 片段相关性不是公式/方法完整覆盖；精读仍走全篇与附录；未部署引擎时原生检索同样保留证据链 |
| DeepTutor `9fb92e0` | [reading/tools.py](https://github.com/HKUDS/DeepTutor/blob/9fb92e0e84b9c5bebf684438964a3750c2a4ec5d/deeptutor/capabilities/reading/tools.py) 版本与locator、原文引语核验；[research_tools.py](https://github.com/HKUDS/DeepTutor/blob/9fb92e0e84b9c5bebf684438964a3750c2a4ec5d/deeptutor/tools/research_tools.py) 版本化论文、页图、不可变代码revision、文献证据矩阵 | literature/study：先定位再取原页和图；原文、译述、摘要分层；experiments：按依赖调用工具 | 不带入教学音视频、完整UI和长期记忆服务；不把研究工具静态审计当代码执行 |
| GPT Academic `d6bde0f` | [Summary](https://github.com/binary-husky/gpt_academic/blob/d6bde0fa54373309bd05823a49bda8da019d2c77/crazy_functions/PDF_Summary.py) 分文件分块；[QA](https://github.com/binary-husky/gpt_academic/blob/d6bde0fa54373309bd05823a49bda8da019d2c77/crazy_functions/PDF_QA.py#L36-L61) 压缩后裁到3200token；[Translate](https://github.com/binary-husky/gpt_academic/blob/d6bde0fa54373309bd05823a49bda8da019d2c77/crazy_functions/PDF_Translate.py) 多解析路径 | literature：批量初筛；study：按页类型和材料选择解析器，分块翻译后统一术语 | 深读问题重新取原文，不只问固定摘要；分块覆盖清单补齐表、式、脚注与附录 |
| ChatPaper `f19b3a4` | [chat_paper.py](https://github.com/kaixindelele/ChatPaper/blob/f19b3a4510c24d49a14549a41de4ad4dd32dc6c1/chat_paper.py) 本地PDF/arXiv、结构化概述与标题启发式选章 | literature：统一输入与轻量初筛；study：概述—方法—结果的导航 | 不以method/approach关键词决定全文覆盖，不带固定4096token限制，不复制受限许可内容 |
| PDFMathTranslate `2d09ac3` | [high_level.py](https://github.com/PDFMathTranslate/PDFMathTranslate/blob/2d09ac3f27dc942e4eb2e51e979b9b7938110961/pdf2zh/high_level.py) 版面、文本/OCR路径；[converter.py](https://github.com/PDFMathTranslate/PDFMathTranslate/blob/2d09ac3f27dc942e4eb2e51e979b9b7938110961/pdf2zh/converter.py) 公式/图表对象与段落分开 | study/delivery：原图原式保留、译文覆盖与版面视觉验收 | 版面保护不证明数字和图内文字翻译正确；不将自动翻译当科学解释 |
| Zotero `f6c78ad` | [annotations.js](https://github.com/zotero/zotero/blob/f6c78ad89f9d87261561525e4917e520d27a86d0/chrome/content/zotero/xpcom/annotations.js) 条目附件下保存摘录、评论、页标签和区域 | literature→publication：稳定文献ID、版本附件、页序号/印刷页/坐标分开，引用回源 | 文件工作流同样可用；不强制用户迁移文献库，不直接改用户数据库 |

量化数据库名为 SSRN，上表的数据库扩展由本套设计补入，非声称上游 paper-lookup 原生包含。

## 自主研究与写作的补充模块

| 模块 | 吸收的机制 | 本套的适配 |
| --- | --- | --- |
| [Orchestra autoresearch](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/0-autoresearch-skill/SKILL.md) | 内层假设—实验—测量、外层综合—方向决策；域技能按环节路由 | 保留双循环和研究状态；以用户目标、已有授权及预算停止。原文的强制20分钟循环、永不停止、外部消息和发布要求不进入本套 |
| [Orchestra ideation](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/21-research-ideation/brainstorming-research-ideas/SKILL.md) | 从问题、矛盾、边界与跨域类比发散，再以可测性收敛 | 文献缺口有证据，假设有竞争解释和反证；不用空泛新颖度分数替研究 |
| [K-Dense hypothesis-generation](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/hypothesis-generation/SKILL.md) | 观察、假设、机制、预测、证据分开，提出能区分解释的测试 | 量化/AI按数据和任务操作化，不带入无关临床模板；真实授权由当前任务确定 |
| [experimental-design](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/experimental-design/SKILL.md)、[statistical-power](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/statistical-power/SKILL.md)、[statistical-analysis](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/statistical-analysis/SKILL.md) | 实验单元、配对/分组、设计先于分析、效应与区间、适用时样本量/灵敏度规划 | 时间序列与实体依赖决定分组及重采样单位，不机械照搬独立样本t检验；结果已知后不写成事前设计 |
| [Orchestra ML writing](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/20-ml-paper-writing/ml-paper-writing/SKILL.md)、[K-Dense scientific-writing](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/scientific-writing/SKILL.md) | 从真实仓库与结果提炼核心贡献、正文围绕证据论证、书目核验 | 保留冻结指标与改变结论的结果；引用未核验就补核验，最终成品不留假引文占位符 |
| [scientific-visualization](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/scientific-visualization/SKILL.md)、[peer-review](https://github.com/K-Dense-AI/scientific-agent-skills/blob/06ce43d059369d7e1d7c3dad9f9df57c120f9368/skills/peer-review/SKILL.md) | 图表数字与单位可回查，独立审阅主张、方法、统计与复现 | 科学审阅和结构校验分开；默认交付本地成果，不沿用原文额外的审批或发送要求 |
| [ARA research-manager](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/22-agent-native-research-artifact/research-manager/SKILL.md) | 阶段结束保留决定、尝试、失败和来源，区分人/AI提出的内容 | 从实际日志和文件提炼记忆，不由回忆生成未发生的研究轨迹 |

## 配套而非主流程的候选

MinerU、Docling：按材料选择的解析器；简单可选文本PDF优先现有轻量路径，复杂公式/表格/扫描转相应解析并核页图。mli/paper-reading：AI论文讲解内容参考，不能替代原始论文。GPT Researcher、STORM：主题检索、问题分解与报告组织参考；本套采用可审查的分工，不把报告生成当完整科研。先前核到 open_deep_research 已归档，不作为新增强依赖。具体安装与API使用前重新核对当前文档与运行条件。

## 许可与维护

方法结构使用独立文字表达。引用来源保留原仓、固定commit与路径；外部代码、提示词、模型或字体若实际引入，应逐项遵守相应许可，并另记依赖。本套不因借鉴流程而继承上游整套软件依赖。ChatPaper 的 CC BY-NC-ND、GPT Academic 的 GPL、PDFMathTranslate/Zotero 的 AGPL 尤其需要与本套独立实现边界区分。
