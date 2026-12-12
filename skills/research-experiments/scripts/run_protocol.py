#!/usr/bin/env python3
"""Execute one reviewed local experiment under a frozen protocol and finite budget."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import time


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, value):
    temporary = path.with_name('.' + path.name + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def execute(protocol_path, run_dir):
    protocol_path, run_dir = protocol_path.resolve(), run_dir.resolve()
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    execution = protocol['execution']
    command = execution['command']
    if not isinstance(command, list) or not command or not all(isinstance(s, str) and s for s in command):
        raise ValueError('execution.command must be a non-empty string array; shell text is not accepted')
    timeout = execution.get('timeout_seconds', 60)
    maximum = protocol['budget']['max_executions']
    if type(timeout) not in (int, float) or timeout <= 0 or type(maximum) is not int or maximum <= 0:
        raise ValueError('positive timeout_seconds and integer max_executions required')
    for key in ('question', 'hypothesis', 'falsification', 'data', 'comparison', 'metrics', 'stop_rule', 'feedback_scope'):
        if not protocol.get(key):
            raise ValueError('missing protocol field: ' + key)
    cwd = Path(execution.get('cwd', '.'))
    cwd = cwd if cwd.is_absolute() else protocol_path.parent / cwd
    cwd = cwd.resolve()
    inputs = []
    for record in execution.get('inputs', []):
        path = Path(record['path'])
        path = path if path.is_absolute() else cwd / path
        if not path.is_file() or digest(path) != record['sha256']:
            raise ValueError('input missing or fingerprint changed: ' + str(path))
        inputs.append(dict(path=str(path.resolve()), sha256=record['sha256']))
    expected = execution.get('outputs', [])
    if not isinstance(expected, list) or not expected or not all(isinstance(s, str) and s for s in expected):
        raise ValueError('execution.outputs needs at least one actual result path')
    fingerprint = digest(protocol_path)
    output_paths = [(Path(s) if Path(s).is_absolute() else cwd / s).resolve() for s in expected]
    protected = {protocol_path, *(Path(i['path']) for i in inputs)}
    if any(path in protected for path in output_paths):
        raise ValueError('an expected output overlaps the protocol or a frozen input')
    run_dir.mkdir(parents=True, exist_ok=True)
    lock = run_dir / '.run.lock'
    try:
        lock_handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError('run lock exists; inspect the prior process before recovering this run directory') from exc
    try:
        with os.fdopen(lock_handle, 'w') as stream:
            stream.write(str(os.getpid()))
        state_path = run_dir / 'state.json'
        state = json.loads(state_path.read_text()) if state_path.exists() else dict(protocol_sha256=fingerprint, inputs=inputs, used=0, last_status='new')
        if state.get('protocol_sha256') != fingerprint or state.get('inputs') != inputs:
            raise ValueError('frozen protocol or inputs differ; use a new run directory for this branch')
        if state.get('last_status') == 'running':
            raise ValueError('prior result is unknown; reconcile its artifacts and ledger before continuing')
        if state['used'] >= maximum:
            raise ValueError('execution budget exhausted')
        state['used'] += 1
        rid = f"run-{state['used']:03d}"
        started = time.time()
        state.update(last_run_id=rid, last_status='running')
        atomic_json(state_path, state)
        log_path = run_dir / (rid + '.log')
        # A completed earlier run is evidence. Preserve its outputs before a rerun
        # can overwrite them, and reject accidental same-name archives.
        archive = run_dir / (rid + '-prior-outputs')
        for i, path in enumerate(output_paths):
            if path.is_file():
                archive.mkdir(exist_ok=True)
                target = archive / (str(i) + '-' + path.name)
                if target.exists():
                    raise ValueError('prior output archive already exists: ' + str(target))
                shutil.copy2(path, target)
                if digest(target) != digest(path):
                    raise ValueError('prior output archive did not verify')
                path.unlink()
        outputs, message = [], ''
        with log_path.open('wb') as log:
            log.write((json.dumps(dict(run_id=rid, command=command, cwd=str(cwd), protocol_sha256=fingerprint), ensure_ascii=False) + '\n').encode())
            log.flush()
            try:
                proc = subprocess.run(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, timeout=timeout, shell=False)
                exit_code = proc.returncode
            except subprocess.TimeoutExpired:
                exit_code, message = 124, 'timeout'
            except OSError as exc:
                exit_code, message = 127, str(exc)
            if exit_code == 0:
                for path in output_paths:
                    if not path.is_file() or path.stat().st_size == 0:
                        message = 'missing or empty expected output: ' + str(path)
                        break
                    snapshot_dir = run_dir / (rid + '-outputs')
                    snapshot_dir.mkdir(exist_ok=True)
                    snapshot = snapshot_dir / (str(len(outputs)) + '-' + path.name)
                    shutil.copy2(path, snapshot)
                    if digest(snapshot) != digest(path):
                        raise ValueError('result snapshot did not verify')
                    outputs.append(dict(path=str(snapshot), sha256=digest(snapshot)))
            status = 'completed' if exit_code == 0 and len(outputs) == len(expected) else 'failed'
            log.write((json.dumps(dict(status=status, exit_code=exit_code, message=message)) + '\n').encode())
        record = dict(id=rid, event_kind='execution', command=command, cwd=str(cwd), status=status,
                      exit_code=exit_code, kind=protocol.get('evidence_level', 'controlled'),
                      protocol_sha256=fingerprint, inputs=inputs, started_unix=started,
                      elapsed_seconds=time.time() - started, log=str(log_path),
                      log_sha256=digest(log_path), outputs=outputs, message=message,
                      budget_used=state['used'], budget_limit=maximum)
        with (run_dir / 'runs.jsonl').open('a', encoding='utf-8') as ledger:
            ledger.write(json.dumps(record, ensure_ascii=False) + '\n')
            ledger.flush()
            os.fsync(ledger.fileno())
        state.update(last_status=status, last_exit_code=exit_code)
        atomic_json(state_path, state)
        return record
    finally:
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('protocol', type=Path)
    parser.add_argument('--run-dir', required=True, type=Path)
    args = parser.parse_args()
    try:
        record = execute(args.protocol, args.run_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps(dict(status='refused', reason=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0 if record['status'] == 'completed' else 1


if __name__ == '__main__':
    sys.exit(main())
