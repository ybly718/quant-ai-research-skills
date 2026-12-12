#!/usr/bin/env python3
"""Freeze a synthetic protocol, then execute the reviewed fixture once."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def run(work):
    work = Path(work).resolve()
    if work.exists() and any(work.iterdir()):
        raise ValueError('Use a new empty work directory; existing runs retain their evidence.')
    work.mkdir(parents=True, exist_ok=True)
    script = work / 'experiment.py'
    shutil.copy2(Path(__file__).with_name('experiment.py'), script)
    protocol = {
        'question': 'Does a fixed training CVaR cap reduce tail loss in both training replay and a specified reverse stress?',
        'hypothesis': 'Both CVaR values decrease compared with the same variance-minimizing baseline.',
        'falsification': 'Either specified CVaR fails to decrease.',
        'data': 'Authored two-asset, 100-scenario fixture defined in the frozen experiment script.',
        'comparison': 'Same 1001-weight grid and variance objective; variant adds training CVaR <= 0.05.',
        'metrics': 'Worst-five mean loss, decimal return units, reported separately for training replay and reverse stress.',
        'feedback_scope': 'One fixed teaching measurement; no candidate search or independent market holdout.',
        'budget': {'max_executions': 1}, 'stop_rule': 'Stop after the single execution or timeout.',
        'execution': {'command': [sys.executable, '-B', str(script)], 'cwd': '.', 'timeout_seconds': 30,
                      'inputs': [{'path': 'experiment.py', 'sha256': hashlib.sha256(script.read_bytes()).hexdigest()}],
                      'outputs': ['results/metrics.json']}}
    protocol_path = work / 'protocol.json'
    protocol_path.write_text(json.dumps(protocol, indent=2) + '\n')
    command = [sys.executable, '-B', str(ROOT / 'skills/research-experiments/scripts/run_protocol.py'),
               str(protocol_path), '--run-dir', str(work / 'run')]
    result = subprocess.run(command, capture_output=True, text=True, timeout=40)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return {'execution': json.loads(result.stdout), 'metrics': json.loads((work / 'results/metrics.json').read_text())}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.work_dir), indent=2))
