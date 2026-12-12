#!/usr/bin/env python3
"""Check research evidence integrity; never execute recorded commands or judge science."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def pointer(value, location):
    if location == '':
        return value
    if not isinstance(location, str) or not location.startswith('/'):
        raise ValueError('JSON pointer must be empty or start with /')
    for token in location[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def validate(manifest):
    manifest = Path(manifest).resolve()
    root = manifest.parent
    errors, warnings = [], []
    counts = dict(sources=0, claims=0, runs=0, artifacts=0)

    def error(message):
        errors.append(message)

    def path_for(value):
        path = Path(value)
        return path.resolve() if path.is_absolute() else (root / path).resolve()

    def file_check(record, label):
        if not isinstance(record, dict) or not record.get('path'):
            error(label + ': missing file path')
            return None
        path = path_for(record['path'])
        if not path.is_file() or path.stat().st_size == 0:
            error(label + ': missing or empty file ' + str(path))
            return None
        expected = record.get('sha256', '')
        if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected):
            error(label + ': missing or invalid SHA-256')
        elif sha256(path) != expected:
            error(label + ': SHA-256 mismatch')
        return path

    try:
        data = json.loads(manifest.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return dict(status='failed', scope='integrity_only', errors=[str(exc)], warnings=[], counts=counts)
    if not isinstance(data, dict):
        return dict(status='failed', scope='integrity_only', errors=['manifest must be an object'], warnings=[], counts=counts)
    if data.get('schema_version') != 1:
        error('schema_version must equal 1')
    paper = data.get('paper', {})
    if not isinstance(paper, dict) or not paper.get('title') or not paper.get('version'):
        error('paper needs title and version')

    sources = {}
    records = data.get('sources', [])
    if not isinstance(records, list) or not records:
        error('sources must be a non-empty list')
        records = []
    for record in records:
        if not isinstance(record, dict):
            error('source must be an object')
            continue
        sid = record.get('id')
        if not isinstance(sid, str) or not sid or sid in sources:
            error('source needs a unique non-empty id')
            continue
        path = file_check(record, 'source ' + sid)
        kind = record.get('kind')
        if kind not in ('pdf', 'code', 'text', 'result'):
            error('source ' + sid + ': invalid kind')
        metadata = dict(record, resolved_path=path)
        if not record.get('url') and not record.get('origin'):
            error('source ' + sid + ': needs url or origin')
        if kind == 'code' and record.get('authorship', 'author') == 'author':
            if not re.fullmatch(r'[0-9a-f]{40}', str(record.get('commit', ''))):
                error('source ' + sid + ': author code needs a fixed 40-character commit')
            if not record.get('repository'):
                error('source ' + sid + ': author code needs repository')
        if path and kind == 'pdf':
            try:
                import fitz
                with fitz.open(path) as doc:
                    actual_pages = len(doc)
                metadata['actual_pages'] = actual_pages
                if record.get('pages') != actual_pages:
                    error('source ' + sid + ': PDF page count mismatch')
            except (ImportError, RuntimeError, ValueError) as exc:
                error('source ' + sid + ': PDF inspection failed: ' + str(exc))
        elif path and kind in ('code', 'text'):
            try:
                metadata['line_count'] = len(path.read_text(encoding='utf-8').splitlines())
            except (OSError, UnicodeError) as exc:
                error('source ' + sid + ': text inspection failed: ' + str(exc))
        sources[sid] = metadata
    counts['sources'] = len(sources)

    claims = data.get('claims', [])
    if not isinstance(claims, list) or not claims:
        error('claims must be a non-empty list')
        claims = []
    claim_ids = set()
    for claim in claims:
        if not isinstance(claim, dict):
            error('claim must be an object')
            continue
        cid = claim.get('id')
        if not isinstance(cid, str) or not cid or cid in claim_ids:
            error('claim needs unique non-empty id')
            continue
        claim_ids.add(cid)
        if not claim.get('statement'):
            error(cid + ': missing statement')
        if claim.get('basis') not in ('paper', 'code', 'derivation', 'toy', 'observed'):
            error(cid + ': invalid evidence basis')
        evidence = claim.get('evidence', [])
        if not isinstance(evidence, list) or not evidence:
            error(cid + ': missing evidence links')
            continue
        for location in evidence:
            if not isinstance(location, dict):
                error(cid + ': evidence link must be an object')
                continue
            source = sources.get(location.get('source_id'))
            if source is None:
                error(cid + ': unknown source id ' + str(location.get('source_id')))
                continue
            kind, path = source.get('kind'), source.get('resolved_path')
            if kind == 'pdf':
                page = location.get('page')
                if type(page) is not int or not 1 <= page <= source.get('actual_pages', 0):
                    error(cid + ': PDF page out of range')
                if not location.get('label'):
                    error(cid + ': PDF evidence needs a readable section/formula/table label')
            elif kind in ('code', 'text'):
                start, end = location.get('line_start'), location.get('line_end')
                if type(start) is not int or type(end) is not int or not 1 <= start <= end <= source.get('line_count', 0):
                    error(cid + ': text/code line range out of bounds')
            elif kind == 'result' and path:
                try:
                    actual = pointer(json.loads(path.read_text(encoding='utf-8')), location['json_pointer'])
                    if 'value' in location and (type(actual) is not type(location['value']) or actual != location['value']):
                        error(cid + ': claimed result value differs from result file')
                except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                    error(cid + ': invalid result locator: ' + str(exc))
    counts['claims'] = len(claim_ids)

    for i, artifact in enumerate(data.get('artifacts', [])):
        file_check(artifact, 'artifact ' + str(i))
        counts['artifacts'] += 1

    protocol_path = None
    if data.get('protocol'):
        protocol_path = file_check(data['protocol'], 'protocol')
        if protocol_path:
            try:
                protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
                for key in ('question', 'hypothesis', 'falsification', 'data', 'comparison', 'metrics', 'budget', 'stop_rule', 'feedback_scope'):
                    if not protocol.get(key):
                        error('protocol: missing ' + key)
            except (OSError, ValueError, AttributeError) as exc:
                error('protocol: invalid JSON: ' + str(exc))
    runs = data.get('runs', [])
    if isinstance(runs, dict):
        run_path = file_check(runs, 'runs file')
        try:
            runs = [json.loads(line) for line in run_path.read_text(encoding='utf-8').splitlines() if line.strip()] if run_path else []
        except (OSError, ValueError) as exc:
            error('runs file: ' + str(exc))
            runs = []
    if not isinstance(runs, list):
        error('runs must be a list or a file record')
        runs = []
    run_ids = set()
    for run in runs:
        if not isinstance(run, dict):
            error('run must be an object')
            continue
        if run.get('event_kind') in ('proposal', 'checkpoint'):
            continue
        rid = str(run.get('id') or run.get('run_id') or '')
        if not rid or rid in run_ids:
            error('execution needs a unique run id')
        run_ids.add(rid)
        command = run.get('command')
        if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
            error('run ' + rid + ': command must be a non-empty string array')
        status, code = run.get('status'), run.get('exit_code')
        if status not in ('completed', 'failed', 'running', 'needs_input'):
            error('run ' + rid + ': invalid actual execution status')
        if status == 'completed' and (type(code) is not int or code != 0):
            error('run ' + rid + ': completed execution needs exit_code 0')
        if status in ('completed', 'failed'):
            file_check(dict(path=run.get('log'), sha256=run.get('log_sha256')), 'run ' + rid + ' log')
        if protocol_path and run.get('protocol_sha256') != sha256(protocol_path):
            error('run ' + rid + ': protocol fingerprint differs')
        for i, output in enumerate(run.get('outputs', [])):
            file_check(output, 'run ' + rid + ' output ' + str(i))
        if status == 'completed' and not run.get('outputs'):
            error('run ' + rid + ': completed execution needs an output artifact')
    counts['runs'] = len(run_ids)

    if data.get('workflow'):
        workflow_path = file_check(data['workflow'], 'workflow')
        if workflow_path:
            try:
                workflow = json.loads(workflow_path.read_text(encoding='utf-8'))
                raw_stages = workflow.get('stages', [])
                if not isinstance(raw_stages, list) or not raw_stages:
                    raise ValueError('stages must be a non-empty list')
                stages = {}
                for stage in raw_stages:
                    sid = stage.get('id')
                    if not isinstance(sid, str) or not sid or sid in stages:
                        raise ValueError('stage IDs must be non-empty and unique')
                    if stage.get('status') not in ('planned', 'running', 'completed', 'failed', 'needs_input', 'not_requested'):
                        raise ValueError('invalid stage status: ' + str(stage.get('status')))
                    stages[sid] = stage
                visiting, visited = set(), set()

                def visit(sid):
                    if sid in visiting:
                        raise ValueError('stage dependency cycle at ' + sid)
                    if sid in visited:
                        return
                    visiting.add(sid)
                    for dep in stages[sid].get('depends_on', []):
                        if dep not in stages:
                            raise ValueError('unknown stage dependency: ' + str(dep))
                        visit(dep)
                    visiting.remove(sid)
                    visited.add(sid)

                for sid in stages:
                    visit(sid)
                for sid, stage in stages.items():
                    if stage.get('status') == 'completed':
                        if not stage.get('artifacts'):
                            error('stage ' + sid + ': completed stage needs artifacts')
                        for artifact in stage.get('artifacts', []):
                            file_check(artifact, 'stage ' + sid)
                        for dep in stage.get('depends_on', []):
                            if stages.get(dep, {}).get('status') != 'completed':
                                error('stage ' + sid + ': dependency is not completed: ' + dep)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                error('workflow: ' + str(exc))
    warnings.append('Integrity checks do not certify claim support, translation coverage, scientific validity or permission to publish.')
    return dict(status='passed' if not errors else 'failed', scope='integrity_only', errors=errors, warnings=warnings, counts=counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = validate(args.manifest)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + '\n', encoding='utf-8')
    print(rendered)
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
