# Quant & AI Research Skills

[中文](README.zh-CN.md) · [Copyable prompts](docs/prompts.zh-CN.md) · [Reading workflow](docs/reading-workflow.md) · [Research workflow](docs/research-workflow.md) · [Research library](docs/library-workflow.md) · [Benchmark](benchmarks/v1/README.md)

Agent skills for evidence-grounded paper reading and bounded research in quantitative finance and AI. Instructions are Chinese-first; the research contracts and Python helpers are portable.

The project has two connected workflows:

- **Read and understand:** identify the paper version → explain the method → check actual author code or mathematics → translate the full paper into Chinese → append the original PDF → hand off a testable research question.
- **Research and test:** define a falsifiable question → freeze the protocol → establish a baseline → run controlled experiments → analyze evidence → independently review → deliver reproducible artifacts.

## Modules

| Skill | Responsibility |
| --- | --- |
| `quant-ai-research` | Goals, stages, dependencies, budgets and evidence handoffs |
| `research-literature` | Discovery, screening, version identity and evidence synthesis |
| `research-paper-study` | Paper explanation, equations, author-code audit and full reading delivery |
| `research-experiments` | Hypotheses, protocols, baselines, bounded experimentation and analysis |
| `research-publication` | Evidence-based writing, independent review and reproducible delivery |
| `research-library` | Private vault, evidence cards, review checks, offline search and verified snapshots |
| `paper-study-pdf` | Chinese reading-volume rendering and exact original-page verification |

A thin coordinator connects focused stage executors. Single-paper requests can invoke the reading skill directly.

## Install

```sh
git clone https://github.com/ybly718/quant-ai-research-skills.git
cd quant-ai-research-skills
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python3 scripts/install.py --dry-run
python3 scripts/install.py
```

The default destination is `~/.codex/skills/`; use `--target PATH` for another skill directory. Existing identical packages are kept. A differing destination stops the whole preflight before installation; review and back up personal edits before replacing a package.

For another agent that supports `SKILL.md`, install the seven sibling directories from `skills/` in its skill directory. Automatic skill discovery is enabled in the included Codex interfaces. Helpers require Python 3.11+; the PDF helper additionally needs PyMuPDF, Pandoc, XeLaTeX and Chinese/TeX Gyre fonts. See the [reading setup](docs/reading-workflow.md).

To add only the library to an existing setup, use `python3 scripts/install.py --only research-library`. See the [local example and acceptance policy](docs/library-workflow.md). The library uses PyMuPDF for source verification. Keep private vaults outside this repository.

## Use

Start with [11 Chinese prompts for seven skills](docs/prompts.zh-CN.md). Paste one block into a Codex chat with your research question and materials. To create a searchable offline page with editable prompts, run `python3 scripts/build_prompt_guide.py --output work/prompts.html` and open the resulting file. The page works locally and only copies text.

```text
Use $research-paper-study to study this paper. Explain the method, compare the
fixed author code, provide the full Chinese translation and append the original
PDF. Verify important claims and leave one falsifiable research question.
```

```text
Use $quant-ai-research for this research question. Establish the available data
and baseline, freeze the metrics and budget, then use $research-experiments for
controlled measurements. Preserve failed attempts and isolate final-test feedback.
```

The existing local runner enforces a protocol fingerprint, per-run-directory execution limits, timeouts, logs and immutable result snapshots. Candidate generation, global search budgeting, remote scheduling and enforced final-test isolation require a project controller and domain-specific tools; these remain explicit [development items](docs/roadmap.md).

## Executable examples and checks

```sh
python3 -m pip install -r requirements-test.txt
python3 scripts/validate.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 examples/bounded-experiment/run_demo.py --work-dir work/demo
python3 benchmarks/reproduce_scores.py --check
```

With the PDF dependencies installed:

```sh
python3 examples/paper-reading/create_fixture.py --output work/fixture/original.pdf
python3 skills/paper-study-pdf/scripts/build_reading_pdf.py \
  --explanation examples/paper-reading/explanation.md \
  --code-review examples/paper-reading/code-review.md \
  --translation examples/paper-reading/translation.md \
  --original work/fixture/original.pdf --output work/fixture/reading.pdf \
  --title 'Synthetic reading example'
python3 tests/pdf_regression.py
```

The examples use authored synthetic inputs. An integrity check verifies file identity and execution records; scientific interpretation and content coverage receive separate review.

## Evaluation

The historical v1 comparison used 10 purposefully selected papers, 234 source pages, nine conditions and 90 submissions. Two independently contextualized judge groups produced 580 anonymous stage-view ratings. The own full workflow averaged **90.80/100**, compared with **84.40** for the no-skill baseline; the paired difference was positive for all ten papers. Scoped skills are compared only on the corresponding stage.

Current instructions include targeted v2 revisions. These are distinct from the frozen v1 scores. The public bundle preserves the first score files byte-for-byte and supports arithmetic recomputation; the paper corpus and complete generation environment are not distributed in this repository. Read the [evaluation scope and provenance](benchmarks/v1/README.md) before interpreting the scores.

## Development and license

[Architecture](docs/architecture.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Source audit](skills/quant-ai-research/references/upstream-map.md)

Project-authored files are available under [MIT](LICENSE). External tools, cited repositories and user-supplied papers retain their respective terms; see [third-party notices](THIRD_PARTY_NOTICES.md).
