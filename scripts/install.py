#!/usr/bin/env python3
"""Install the selected sibling packages after a complete, non-destructive preflight."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('quant-ai-research', 'research-literature', 'research-paper-study',
            'research-experiments', 'research-publication', 'paper-study-pdf',
            'research-library')


def manifest(directory):
    files = {}
    for path in sorted(directory.rglob('*')):
        if '__pycache__' in path.parts:
            continue
        if path.is_symlink():
            raise ValueError('Review symlink before installation: ' + str(path))
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def install(target, dry_run=False, only=None):
    target = Path(target).expanduser().absolute()
    plans = []
    if only is not None and only not in PACKAGES:
        raise ValueError('Unknown package: ' + str(only))
    for name in ((only,) if only else PACKAGES):
        source, destination = ROOT / 'skills' / name, target / name
        expected = manifest(source)
        if not expected or 'SKILL.md' not in expected:
            raise ValueError('Incomplete source package: ' + name)
        if destination.is_symlink():
            raise ValueError('Review existing destination symlink: ' + str(destination))
        if destination.exists():
            if not destination.is_dir() or manifest(destination) != expected:
                raise ValueError('Existing package differs; review and back up personal changes: ' + str(destination))
            action = 'unchanged'
        else:
            action = 'install'
        plans.append({'skill': name, 'action': action, 'files': len(expected), 'target': str(destination)})
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
        for plan in plans:
            if plan['action'] == 'unchanged':
                continue
            name = plan['skill']
            with tempfile.TemporaryDirectory(prefix='.research-skill-', dir=target) as temporary:
                staged = Path(temporary) / name
                shutil.copytree(ROOT / 'skills' / name, staged, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
                if manifest(staged) != manifest(ROOT / 'skills' / name):
                    raise ValueError('Staged package failed hash verification: ' + name)
                staged.rename(target / name)
    return {'mode': 'dry_run' if dry_run else 'installed', 'packages': plans}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex'))) / 'skills'
    parser.add_argument('--target', type=Path, default=default)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--only', choices=PACKAGES, help='Install one independent package')
    args = parser.parse_args()
    try:
        print(json.dumps(install(args.target, args.dry_run, args.only), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
