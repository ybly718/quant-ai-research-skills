#!/usr/bin/env python3
"""Build a Chinese paper-study PDF and append the untouched original PDF."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlparse

try:
    import fitz
except ImportError as exc:
    raise SystemExit("Missing PyMuPDF: run with a Python environment containing fitz.") from exc

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "study-template.tex"
PARTS = ("第一部分　论文讲解", "第二部分　作者代码对照", "第三部分　中文全文译文",
         "第四部分　论文原文 PDF")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command):
    proc = subprocess.run(command, text=True, encoding="utf-8", capture_output=True)
    if proc.returncode:
        raise RuntimeError("Command failed: " + str(command[0]) + "\n" +
                           proc.stdout[-6000:] + proc.stderr[-2500:])
    return proc.stdout


def locate(name, override):
    value = override or shutil.which(name)
    if not value:
        raise RuntimeError("Missing executable: " + name + "; set --" + name + " to its path.")
    return value


def text_of(node):
    if isinstance(node, dict):
        if node.get("t") == "Str":
            return node["c"]
        if node.get("t") in ("Space", "SoftBreak", "LineBreak"):
            return " "
        return "".join(text_of(v) for v in node.values())
    if isinstance(node, list):
        return "".join(text_of(v) for v in node)
    return ""


def find_image(node):
    if isinstance(node, dict):
        if node.get("t") == "Image":
            return node
        children = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return None
    for value in children:
        image = find_image(value)
        if image:
            return image
    return None


def table_height(block):
    c = block["c"]
    rows = len(c[3][1]) + sum(len(body[2]) + len(body[3]) for body in c[4])
    return min(330, 36 + 22*rows)


def image_height(image):
    width = dict(image["c"][0][2]).get("width", "100%")
    if width.endswith("%"):
        points = 476*float(width[:-1])/100
    else:
        match = re.fullmatch(r"([0-9.]+)(pt|px|mm|cm|in)", width)
        if not match:
            raise RuntimeError("Use an image width in %, pt, px, mm, cm or in: " + width)
        factor = {"pt": 1, "px": .75, "mm": 72/25.4, "cm": 72/2.54, "in": 72}[match[2]]
        points = float(match[1])*factor
    with fitz.open(image["c"][2][0]) as image_doc:
        rect = image_doc[0].rect
        return points*rect.height/rect.width


def prepare_nodes(node, source_dir, prefix, images):
    if isinstance(node, dict):
        kind = node.get("t")
        if kind == "Header":
            node["c"][0] = min(6, node["c"][0]+1)
            attrs = node["c"][1]
            if attrs[0]:
                attrs[0] = prefix + attrs[0]
        elif kind == "Link" and node["c"][2][0].startswith("#"):
            node["c"][2][0] = "#" + prefix + node["c"][2][0][1:]
        elif kind == "Image":
            target = node["c"][2][0]
            parsed = urlparse(target)
            if parsed.scheme not in ("", "file"):
                raise RuntimeError("Images must be local files: " + target)
            path = Path(unquote(parsed.path))
            path = (source_dir / path).resolve() if not path.is_absolute() else path.resolve()
            if not path.is_file():
                raise RuntimeError("Missing image: " + str(path))
            node["c"][2][0] = str(path)
            images[str(path)] = digest(path)
            attributes = node["c"][0][2]
            if not any(key in ("width", "height") for key, _ in attributes):
                # Pandoc can otherwise use a raster's natural size, which may
                # exceed the text area. Bound both width and portrait height.
                with fitz.open(path) as picture:
                    rect = picture[0].rect
                    fraction = min(1.0, 580 * rect.width / (476 * rect.height))
                attributes.append(["width", str(round(100 * fraction, 2)) + "%"])
        elif kind == "Table":
            columns = node["c"][2]
            if all(c[1]["t"] == "ColWidthDefault" for c in columns):
                n = len(columns)
                widths = {2: [.42, .58], 3: [.27, .30, .43],
                          4: [.28, .24, .24, .24], 5: [.34, .165, .165, .165, .165]}
                for column, width in zip(columns, widths.get(n, [1/n]*n)):
                    column[1] = {"t": "ColWidth", "c": width}
        for child in node.values():
            prepare_nodes(child, source_dir, prefix, images)
    elif isinstance(node, list):
        for child in node:
            prepare_nodes(child, source_dir, prefix, images)


def paginate(blocks):
    result = []
    for index, block in enumerate(blocks):
        following = []
        for candidate in blocks[index+1:index+4]:
            if candidate.get("t") == "Header":
                break
            following.append(candidate)
        caption = text_of(block).replace(" ", "")
        table = next((b for b in following if b.get("t") == "Table"), None)
        reserve = 0
        if block.get("t") == "Para" and table:
            inlines = block.get("c", [])
            short_title = len(inlines) == 1 and inlines[0].get("t") == "Strong"
            if short_title or re.match(r"^(原文)?表|^Table", caption):
                reserve = table_height(table)+70
        if block.get("t") == "Header" and following:
            reserve = max(reserve, 95)
            if table:
                reserve = max(reserve, table_height(table)+85)
            nearby_image = next((find_image(b) for b in following if find_image(b)), None)
            if nearby_image:
                reserve = max(reserve, image_height(nearby_image)+150)
        image = find_image(block)
        if image and following and re.match(r"^(原文)?图|^Figure", text_of(following[0]).strip()):
            reserve = max(reserve, image_height(image)+70)
        if block.get("t") == "Table":
            reserve = max(reserve, table_height(block))
        if reserve:
            result.append({"t": "RawBlock", "c": ["latex", r"\Needspace{" +
                                                  str(round(min(650, reserve))) + "pt}"]})
        result.append(block)
    return result


def atomic_copy(source, target):
    target = Path(target)
    with tempfile.NamedTemporaryFile(prefix="."+target.stem+"-", dir=target.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def build(args):
    display = getattr(args, "display", False)
    markdowns = [Path(args.explanation).resolve(), Path(args.code_review).resolve(),
                 Path(args.translation).resolve()]
    original_path, output = Path(args.original).resolve(), Path(args.output).resolve()
    if output.suffix.lower() != ".pdf" or output == original_path:
        raise RuntimeError("Output must be a .pdf path different from the original paper.")
    for path in markdowns + [original_path, TEMPLATE]:
        if not path.is_file():
            raise RuntimeError("Missing input: " + str(path))
    pandoc, xelatex = locate("pandoc", args.pandoc), locate("xelatex", args.xelatex)
    original = fitz.open(original_path)
    if original.needs_pass or not len(original):
        raise RuntimeError("Original PDF must be readable and have at least one page.")
    original_count = len(original)
    source_title = args.source_title or original.metadata.get("title") or original_path.stem
    images, combined = {}, None
    for i, path in enumerate(markdowns):
        document = json.loads(run([pandoc, str(path), "--from=markdown+tex_math_dollars+raw_tex", "--to=json"]))
        prepare_nodes(document["blocks"], path.parent, "part"+str(i+1)+"-", images)
        header = {"t": "Header", "c": [1, ["part-"+str(i+1), [], []],
                                       [{"t": "Str", "c": PARTS[i]}]]}
        if combined is None:
            combined = document
            if display:
                # The first visible heading belongs to the paper itself. Keep the part in bookmarks.
                header = {"t": "RawBlock", "c": ["latex", r"\pdfbookmark[1]{" +
                                                  PARTS[0] + "}{part-one}"]}
                # In a display explanation, one top-level Markdown heading = one visual module.
                # Leave subsections, the code comparison and the translation free flowing.
                modules, seen = [], False
                for block in document["blocks"]:
                    if block.get("t") == "Header" and block["c"][0] == 2:
                        if seen:
                            modules.append({"t": "RawBlock", "c": ["latex", r"\clearpage"]})
                        seen = True
                    modules.append(block)
                document["blocks"] = modules
            combined["blocks"] = [header] + document["blocks"]
        else:
            combined["blocks"].extend([header] + document["blocks"])
    if not display:
        combined["blocks"].extend([
            {"t": "Header", "c": [1, ["original-paper", [], []], [{"t": "Str", "c": PARTS[3]}]]},
            {"t": "Para", "c": [{"t": "Str", "c": "以下附上完整原文，共" + str(original_count) +
                               "页，保留原始页面内容、尺寸和版式。"}]}])
    combined["blocks"] = paginate(combined["blocks"])
    combined["meta"] = {key: {"t": "MetaString", "c": value} for key, value in
                        {"title": args.title, "shorttitle": args.title[:24],
                         "subtitle": "论文讲解 · 作者代码对照 · 中文全文译文 · 原文附录",
                         "author": args.author or "", "source_title": source_title}.items()}
    combined["meta"]["display"] = {"t": "MetaBool", "c": display}
    with tempfile.TemporaryDirectory(prefix="paper-study-pdf-") as temporary:
        work = Path(temporary)
        ast_path, tex = work / "document.json", work / "document.tex"
        ast_path.write_text(json.dumps(combined, ensure_ascii=False), encoding="utf-8")
        run([pandoc, str(ast_path), "--from=json", "--standalone",
             "--template="+str(TEMPLATE), "--output="+str(tex)])
        for _ in range(2):
            run([xelatex, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
                 "-output-directory="+str(work), str(tex)])
        log = (work / "document.log").read_text(encoding="utf-8", errors="replace")
        problems = re.findall(r"(?:Overfull[^\n]*|Missing character[^\n]*)", log)
        if problems:
            raise RuntimeError("Fix PDF layout/glyph problems before replacing the output:\n" +
                               "\n".join(problems[:15]))
        generated = fitz.open(work / "document.pdf")
        generated_count = len(generated)
        toc = generated.get_toc()
        # Keep the original as the base document. Inserting its pages into a new
        # PDF can discard page /Group transparency dictionaries and document
        # OutputIntents even when the content streams are byte-identical.
        # Prepending our generated pages preserves the source object graph.
        original.insert_pdf(generated, start_at=0)
        if display:
            toc.append([1, PARTS[3], generated_count+1])
        toc.extend([2, "原文 PDF 第"+str(i+1)+"页", generated_count+i+1] for i in range(original_count))
        original.set_toc(toc)
        original.set_metadata({"title": args.title, "author": args.author or "",
                                "subject": "论文讲解、作者代码对照、中文译文与原文合订"})
        candidate = work / "candidate.pdf"
        original.save(candidate, garbage=3, deflate=True)
        generated.close()
        original.close()
        # Fresh handles avoid carrying font-render caches from earlier operations.
        source, final = fitz.open(original_path), fitz.open(candidate)
        original_matches = []
        for i in range(original_count):
            left, right = source[i], final[generated_count+i]
            a, b = left.get_pixmap(alpha=False), right.get_pixmap(alpha=False)
            original_matches.append(left.rect == right.rect and left.read_contents() == right.read_contents()
                                    and a.width == b.width and a.height == b.height and a.samples == b.samples)
        if not all(original_matches):
            raise RuntimeError("Appended original pages differ from the original PDF.")
        for i in range(generated_count):
            page = final[i]
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        x0, y0, x1, y1 = span["bbox"]
                        if x0 < -1 or y0 < -1 or x1 > page.rect.width+1 or y1 > page.rect.height+1:
                            raise RuntimeError("Out-of-page text on generated page "+str(i+1))
        headings = [row for row in final.get_toc() if row[0] == 1]
        if [row[1] for row in headings] != list(PARTS):
            raise RuntimeError("Expected four main sections in the PDF bookmarks.")
        previews = []
        if args.preview_dir:
            preview_dir = Path(args.preview_dir).resolve()
            preview_dir.mkdir(parents=True, exist_ok=True)
            for i in range(generated_count):
                path = preview_dir / ("page-"+str(i+1).zfill(3)+".png")
                final[i].get_pixmap(matrix=fitz.Matrix(1.3, 1.3)).save(path)
                previews.append(str(path))
        report = {"automated_status": "passed", "visual_review": "pending",
                  "layout": "display" if display else "reading",
                  "scientific_and_code_review": "not assessed by this builder; verify against paper and code",
                  "pdf_pages": len(final), "generated_pages": generated_count, "original_pages": original_count,
                  "parts": [{"title": title, "physical_start_page": page} for _, title, page in headings],
                  "original_physical_range": [generated_count+1, generated_count+original_count],
                  "original_content_and_pixel_match": original_matches, "pdf_sha256": digest(candidate),
                  "input_sha256": {str(p): digest(p) for p in markdowns+[original_path]},
                  "image_sha256": images, "template_sha256": digest(TEMPLATE),
                  "generator_sha256": digest(__file__),
                  "tools": {"pandoc": run([pandoc, "--version"]).splitlines()[0],
                            "xelatex": run([xelatex, "--version"]).splitlines()[0]},
                  "latex_problems": problems,
                  "latex_warnings": [s for s in log.splitlines() if "Warning:" in s],
                  "preview_files": previews}
        audit = work / "audit.json"
        audit.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        final.close()
        source.close()
        output.parent.mkdir(parents=True, exist_ok=True)
        atomic_copy(candidate, output)
        audit_output = output.with_suffix(".audit.json")
        atomic_copy(audit, audit_output)
    return {"pdf": str(output), "audit": str(audit_output), "pdf_pages": report["pdf_pages"],
            "original_pages_unchanged": True, "visual_review": "pending"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("explanation", "code-review", "translation", "original", "output", "title"):
        parser.add_argument("--"+flag, required=True)
    parser.add_argument("--author", default="")
    parser.add_argument("--display", action="store_true",
                        help="Start with the explanation. Put each explanation H1 on a new page, "
                             "skip the cover, printed contents and appendix divider, and keep bookmarks.")
    parser.add_argument("--source-title")
    parser.add_argument("--preview-dir")
    parser.add_argument("--pandoc")
    parser.add_argument("--xelatex")
    try:
        result = build(parser.parse_args())
    except (RuntimeError, OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
