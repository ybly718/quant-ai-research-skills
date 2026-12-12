# 文献阅读工作流

批量材料由 `$research-literature` 完成检索、身份核准、版本归并和筛选。核心论文交给 `$research-paper-study`，单篇请求可以直接从精读开始。

## 默认完整交付

1. 固定原文版本、来源与PDF指纹；作者仓库固定commit。
2. 从研究问题讲到符号、概念、方法、公式和实验，逐步解释输入/运算/输出。
3. 核对实际作者代码的调用路径，或理论假设、单位与推导；执行影响核心理解的最小检查。
4. 按“讲解→代码/数学对照→完整中文译文→原文PDF”形成阅读材料。
5. 核验图表物理页、印刷页、行列、单位与样本期，检查译文覆盖、成品版面及研究交接。

独立审阅从原文、固定代码与实际结果开始。内容审阅、自动完整性检查和PDF视觉验收分别记录。

对着讲解 PDF 展示时，在下方命令附加 `--display`。按总图和模块编排讲解稿，每个一级标题从新页开始，原图局部、符号与公式、相邻步骤就地对应。展示版直接从正文开始，保留书签和原文。详见[展示版验收](../skills/research-paper-study/references/delivery.md)。

## PDF依赖与本地示例

需要 Python 3.11+、`requirements-test.txt` 中的PyMuPDF、Pandoc、XeLaTeX、CTeX/Fandol和TeX Gyre字体。Debian/Ubuntu的依赖安装示例：

```sh
sudo apt-get update
sudo apt-get install -y pandoc texlive-xetex texlive-lang-chinese texlive-latex-extra texlive-fonts-recommended fonts-texgyre
python3 -m pip install -r requirements-test.txt
```

macOS可使用完整MacTeX以及Pandoc。建议按仓库README创建并激活独立 `.venv`；先用 `pandoc --version`、`xelatex --version` 和 `python -c 'import fitz'` 检查环境。

```sh
python3 examples/paper-reading/create_fixture.py --output work/fixture/original.pdf
python3 skills/paper-study-pdf/scripts/build_reading_pdf.py \
  --explanation examples/paper-reading/explanation.md \
  --code-review examples/paper-reading/code-review.md \
  --translation examples/paper-reading/translation.md \
  --original work/fixture/original.pdf --output work/fixture/reading.pdf \
  --title 'Synthetic reading example'
```

该示例原文由项目生成，用来验证交付管线。实际论文的全文翻译需自行取得有权处理的原文，并按全文目录、图表、公式和附录逐项验收。

```text
使用 $research-paper-study 完整精读这篇论文。
固定原文和作者代码版本，按四部分交付；关键疑点实际核查。
允许独立审阅agent复核核心结论。
最后给出可迁移机制、数据需求和一个可证伪问题。
```

## 精读后的入库

用户希望保留论文时，用 [research-library](library-workflow.md) 查重并复核。交接原文、版本、机制、同表结果、最小核查、局限和可证伪问题。完整合订本核验后进入核心精读。本人已读由用户确认。
