#!/usr/bin/env python3
"""Build the offline Chinese prompt picker from its Markdown source."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/prompts.zh-CN.md"
TEMPLATE = ROOT / "scripts/templates/prompt-guide.html.in"
# Stable link targets are independent of the Markdown heading slugs.
ROUTES = {
    "阅读并入库": ("read", "quant-ai-research", "阅读文献 精读复核 PDF"),
    "自主研究全流程": ("auto", "quant-ai-research", "Auto Research 自主科研"),
    "维护知识库": ("maintain", "research-library", "整理 巡检 去重 Obsidian Zotero"),
    "科研总控": ("plan", "quant-ai-research", "续跑 选题 研究计划"),
    "文献调研": ("search", "research-literature", "文献搜索 综述 找论文"),
    "论文精读": ("study", "research-paper-study", "精读文献 源码 推导"),
    "精读合订本": ("pdf", "paper-study-pdf", "PDF 排版 翻译"),
    "自主实验": ("experiment", "research-experiments", "Auto Research 复现 回测"),
    "写作与交付验收": ("publish", "research-publication", "审稿 独立审阅 归档"),
    "保存文献": ("save", "research-library", "知识库 入库 保存论文 收藏"),
    "查找已有知识": ("recall", "research-library", "知识库 检索 复用 RAG"),
}


def parse(text):
    entries = []
    group = None
    sections = re.split(r"^(#{2,3}) (.+?)\s*$", text, flags=re.M)
    for level, label, body in zip(sections[1::3], sections[2::3], sections[3::3], strict=True):
        if level == "##":
            group = label
            continue
        if label not in ROUTES or group not in ("单项调用", "组合流程"):
            raise ValueError("Unknown prompt or group: " + label)
        slug, skill, tags = ROUTES[label]
        match = re.fullmatch(r"(.+?)\n\n\x60{3}text\n(.+?)\n\x60{3}", body.strip(), re.S)
        if not match or match[2].splitlines()[0] != "$" + skill:
            raise ValueError("Wrong skill invocation: " + label)
        entries.append(dict(id=slug, title=label, group=group, help=match[1],
                            text=match[2], skill="$" + skill, tags=tags))
    if [e["title"] for e in entries] != list(ROUTES):
        raise ValueError("Missing, reordered or duplicate prompts")
    used = {name for e in entries for name in re.findall(r"\$([a-z-]+)", e["text"])}
    installed = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    if used != installed or {e["skill"][1:] for e in entries} != installed:
        raise ValueError("Every bundled skill needs a valid direct example")
    return entries


def render():
    data = json.dumps(parse(SOURCE.read_text(encoding="utf-8")), ensure_ascii=False)
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count("@@PROMPTS@@") != 1:
        raise ValueError("Expected one data slot")
    return template.replace("@@PROMPTS@@", data.replace("<", r"\u003c"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    path = cli.parse_args().output
    if path.suffix.lower() != ".html" or path.is_symlink():
        cli.error("Select an HTML output file")
    data = render().encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            cli.error("Choose a new output name to preserve the existing file")
    else:
        with path.open("xb") as stream:
            stream.write(data)
    print(path)


if __name__ == "__main__":
    main()
