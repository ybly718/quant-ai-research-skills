# 量化与 AI 科研 Skills

[English](README.md) · [调用速查](docs/prompts.zh-CN.md) · [文献阅读配置](docs/reading-workflow.md) · [自主研究配置](docs/research-workflow.md) · [论文知识库](docs/library-workflow.md) · [评测与范围](benchmarks/v1/README.md)

**想直接调用？** 打开[科研 Skills 调用速查](docs/prompts.zh-CN.md)，从 8 个单项用法和 3 套组合流程中选一条，复制到 Codex 对话框。想离线搜索和编辑模板，可运行 `python3 scripts/build_prompt_guide.py --output work/prompts.html`，再用浏览器打开生成的文件。

面向量化金融与AI技术论文的科研技能套件。以证据、实际运行和可复现交付连接两条路线：

- **阅读学习：** 固定原文版本 → 讲清论文 → 对照作者代码/数学 → 中文全文译文 → 附原文PDF → 提炼研究问题。
- **自主研究：** 可证伪问题 → 冻结协议 → 跑通基线 → 受控实验 → 分析与下一轮决定 → 写作、独立审阅和复现归档。

## 七个模块

| 调用 | 职责 |
| --- | --- |
| `$quant-ai-research` | 轻总控：研究目标、阶段、预算、依赖和交接 |
| `$research-literature` | 检索、筛选、版本核准、证据矩阵和研究缺口 |
| `$research-paper-study` | 精读、公式/信息流、作者代码和完整阅读交付 |
| `$research-experiments` | 假设、冻结协议、基线、实验循环与统计分析 |
| `$research-publication` | 证据成稿、独立审阅、复现与归档 |
| `$research-library` | 私人文献分层、证据卡、独立复核、检索、复用记录与备份恢复 |
| `$paper-study-pdf` | 中文合订排版、原文页内容/像素核验 |

单项任务直接进入对应模块，多阶段研究由总控接续；各阶段以实际文件、来源和指纹交接。

## 安装与使用

```sh
git clone https://github.com/ybly718/quant-ai-research-skills.git
cd quant-ai-research-skills
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python3 scripts/install.py --dry-run
python3 scripts/install.py
```

默认安装到 `~/.codex/skills/`，可用 `--target PATH` 指定其他目录。安装前检查所选包，发现既有文件存在差异时保留个人版本。已有前六个技能时可用 `python3 scripts/install.py --only research-library` 单独安装知识库。真实论文和个人记录保存在公开仓库之外。

示例请求：

```text
使用 $research-paper-study 完整精读这篇论文。
按“讲解→作者代码对照→中文全文译文→原文PDF”交付。
固定论文版本和作者commit，实际核查关键公式、信息流和结果表。
最后交接可迁移机制、数据需求与一个可证伪研究问题。
```

```text
使用 $quant-ai-research 围绕这个问题开展研究。
先核实数据与基线，再冻结比较口径和预算。
使用 $research-experiments 实测，保留全部失败，隔离最终测试反馈。
根据真实结果完成分析、审阅与复现交付。
```

已有技能规范和本地有限次运行器。跨候选自动生成、全局预算控制、远程调度和进程级最终留出隔离，需要在具体项目中接入控制器与评价器，见[开发路线](docs/roadmap.md)。

## 实测与验证

历史v1比较：10篇234页、9条件90份交付，290个匿名阶段视图、两组独立评分共580份视图评分。整链平均分为自有完整90.80、去总控89.30、K-Dense七模块组合86.85、Orchestra六模块组合86.60、无技能基线84.40。单项只比较对应环节。

当前源稿含v2定向修订，正式分数属于冻结v1。公开包保存20份首次评分原字节、解盲后的视图映射、量表和算分脚本；算分可重做。论文原文及完整生成环境的获取范围见[评测说明](benchmarks/v1/README.md)。

```sh
python3 -m pip install -r requirements-test.txt
python3 scripts/validate.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 examples/bounded-experiment/run_demo.py --work-dir work/demo
python3 benchmarks/reproduce_scores.py --check
```

PDF依赖与可运行示例见[阅读配置](docs/reading-workflow.md)。源码使用 [MIT](LICENSE) 许可证；引用的研究及外部工具见[来源与第三方说明](THIRD_PARTY_NOTICES.md)。
