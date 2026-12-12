#!/usr/bin/env python3
"""Check bundled structure, local links, Python syntax and public-file hygiene."""
import json
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('quant-ai-research', 'research-literature', 'research-paper-study',
            'research-experiments', 'research-publication', 'paper-study-pdf',
            'research-library')


def validate(root=ROOT):
    errors, links, files = [], 0, 0
    for name in PACKAGES:
        directory = root / 'skills' / name
        entry = directory / 'SKILL.md'
        if not entry.is_file():
            errors.append('Missing skill: ' + name)
            continue
        text = entry.read_text()
        header = text.split('---', 2)
        if len(header) != 3 or not re.search(r'^name: ' + re.escape(name) + r'\s*$', header[1], re.M):
            errors.append('Invalid skill name/frontmatter: ' + name)
        if len(header) != 3 or not re.search(r'^description: .+', header[1], re.M):
            errors.append('Missing description: ' + name)
        interface = directory / 'agents/openai.yaml'
        if not interface.is_file() or 'allow_implicit_invocation: true' not in interface.read_text():
            errors.append('Missing automatic-discovery interface: ' + name)
    private_patterns = {
        'absolute home directory': r'/Users/[A-Za-z0-9_.-]+/|/home/[A-Za-z0-9_.-]+/',
        'macOS temporary account directory': r'/private/var/folders/[a-z0-9]+/',
        'private conversation identity': r'\b01a[0-9a-f]{5}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b',
        'GitHub credential': r'\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b',
        'private key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    }
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if any(part in ('.git', '.venv', '__pycache__', 'work', 'dist', 'build') for part in relative.parts):
            continue
        if path.is_symlink():
            errors.append('Unexpected symlink: ' + str(relative))
            continue
        if not path.is_file():
            continue
        files += 1
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeError:
            errors.append('Review binary before public release: ' + str(relative))
            continue
        for label, pattern in private_patterns.items():
            if re.search(pattern, text):
                errors.append(label + ': ' + str(relative))
        if path.suffix == '.json':
            try:
                json.loads(text)
            except ValueError as exc:
                errors.append(str(relative) + ': ' + str(exc))
        if path.suffix == '.py':
            try:
                compile(text, str(path), 'exec')
            except SyntaxError as exc:
                errors.append(str(relative) + ': ' + str(exc))
        if path.suffix == '.md':
            for match in re.finditer(r'\]\(([^)\n]+)\)', text):
                target = match.group(1).strip('<>')
                if target.startswith(('http://', 'https://', '#', 'mailto:')):
                    continue
                target = unquote(target.split('#')[0])
                if not target:
                    continue
                links += 1
                if not (path.parent / target).is_file():
                    errors.append('Missing link in ' + str(relative) + ': ' + target)
    return {'status': 'failed' if errors else 'passed', 'skill_count': len(PACKAGES),
            'public_files_checked': files, 'local_links_checked': links, 'errors': errors}


if __name__ == '__main__':
    result = validate()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(bool(result['errors']))
