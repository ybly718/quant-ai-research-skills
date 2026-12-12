# Sources and third-party tools

The skill instructions, Python helpers, synthetic examples and repository documentation were authored for this project. The project license is MIT. The audited upstream source mechanisms are documented with fixed commits in [upstream-map.md](skills/quant-ai-research/references/upstream-map.md) and [sources.lock.json](skills/quant-ai-research/references/sources.lock.json).

Upstream prompts and application code are not vendored by this release. The source inventory enumerates file identities and review scope. It does not grant rights to upstream software.

| Referenced project | License recorded at the audited revision |
| --- | --- |
| K-Dense-AI/scientific-agent-skills | MIT |
| Orchestra-Research/AI-Research-SKILLs | MIT |
| Future-House/paper-qa | Apache-2.0 |
| HKUDS/DeepTutor | Apache-2.0 |
| binary-husky/gpt_academic | GPL-3.0 |
| kaixindelele/ChatPaper | CC-BY-NC-ND-4.0 |
| PDFMathTranslate/PDFMathTranslate | AGPL-3.0 |
| zotero/zotero | AGPL-3.0 |

The optional PDF pipeline calls separately installed tools. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) has its own AGPL/commercial licensing; [Pandoc](https://github.com/jgm/pandoc) is GPL software. XeLaTeX, CTeX and the fonts are supplied by the user's TeX distribution. These dependencies and their licenses are separate from the project-authored files. Dependency source or binaries are not redistributed here.

The benchmark publishes project-authored judgments and bibliographic identities. Papers, original PDF figures, author repositories and market datasets retain their own rights. The PDF helper accepts material the user is authorized to process; generated documents inherit the rights and disclosure constraints of their inputs.
