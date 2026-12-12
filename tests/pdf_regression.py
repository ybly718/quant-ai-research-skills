#!/usr/bin/env python3
"""Run real PDF assembly with an authored source and check preservation/failure."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / 'skills/paper-study-pdf/scripts/build_reading_pdf.py'
spec = importlib.util.spec_from_file_location('source_fixture', ROOT / 'examples/paper-reading/create_fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    with tempfile.TemporaryDirectory(prefix='reading-pdf-regression-') as temporary:
        root = Path(temporary)
        source = fixture.create(root / 'original.pdf')
        explanation, code, translation = [root / name for name in ('explanation.md', 'code.md', 'translation.md')]
        with fitz.open(source) as original:
            original[0].get_pixmap(matrix=fitz.Matrix(2, 2), clip=fitz.Rect(0, 0, 612, 180)).save(root / 'wide-source.png')
        explanation.write_text('# 回归测试\n\n中文公式 $y=x^2$。此为排版测试。\n\n![](wide-source.png)\n')
        code.write_text('# 代码核查\n\n原始页面必须保留内容和透明组。\n')
        translation.write_text('# 测试文本\n\n此夹具不声称提供真实论文全文译文。\n')
        output = root / 'test.pdf'
        command = [sys.executable, '-B', str(BUILDER), '--explanation', str(explanation),
                   '--code-review', str(code), '--translation', str(translation),
                   '--original', str(source), '--output', str(output), '--title', '合订回归测试']
        built = subprocess.run(command, capture_output=True, text=True, timeout=180)
        assert built.returncode == 0, built.stdout + built.stderr
        audit = json.loads(output.with_suffix('.audit.json').read_text())
        assert audit['original_content_and_pixel_match'] == [True, True]
        with fitz.open(output) as document:
            start = audit['original_physical_range'][0] - 1
            assert '/Group' in document.xref_object(document[start].xref)
            assert '中文' in ''.join(document[i].get_text() for i in range(start))
            assert len([row for row in document.get_toc() if row[0] == 1]) == 4
        before = digest(output), digest(output.with_suffix('.audit.json'))
        display = root / 'display.pdf'
        explanation.write_text(explanation.read_text() + '\n# 第二个模块\n\n这一步输出标量。\n')
        compact = [str(display) if s == str(output) else s for s in command] + ['--display']
        ret = subprocess.run(compact, capture_output=True, text=True, timeout=180)
        assert ret.returncode == 0, ret.stdout + ret.stderr
        report = json.loads(display.with_suffix('.audit.json').read_text())
        assert audit['layout'] == 'reading' and report['layout'] == 'display'
        assert report['original_content_and_pixel_match'] == [True, True]
        with fitz.open(display) as doc:
            toc = [r for r in doc.get_toc() if r[0] == 1]
            assert [r[2] for r in toc] == [1, 3, 4, 5], toc
            assert len(doc) == 6 and report['original_physical_range'] == [5, 6]
            assert '中文' in doc[0].get_text() and doc[0].get_images()
            assert '第二个模块' in doc[1].get_text()
            assert '原始页面' in doc[2].get_text() and '测试文本' in doc[3].get_text()
            assert '/Group' in doc.xref_object(doc[4].xref)
            assert '以下附上完整原文' not in ''.join(p.get_text() for p in doc)
        explanation.write_text('# Missing image fixture\n\n![](missing.png)\n')
        failed = subprocess.run(command, capture_output=True, text=True, timeout=180)
        assert failed.returncode != 0 and 'Missing image' in failed.stderr
        assert (digest(output), digest(output.with_suffix('.audit.json'))) == before
        print(json.dumps({'status': 'passed', 'exact_original_pages': 2, 'display_layout': True,
                          'transparency_group_preserved': True, 'chinese_and_bookmarks': True,
                          'failed_build_preserves_existing_output': True}))


if __name__ == '__main__':
    main()
