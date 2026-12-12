#!/usr/bin/env python3
"""Exercise the local runner against real short-lived subprocesses."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/research-experiments/scripts/run_protocol.py'
spec = importlib.util.spec_from_file_location('run_protocol', SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class ProtocolRunner(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='protocol-runner-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.script = self.root / 'step.py'
        self.script.write_text("import json,time\nfrom pathlib import Path\nPath('metrics.json').write_text(json.dumps({'fixture_timestamp':time.time_ns()}))\n")
        self.protocol = {k: 'runner test fixture' for k in ('question', 'hypothesis', 'falsification', 'data', 'comparison', 'metrics', 'stop_rule', 'feedback_scope')}
        self.protocol.update(budget={'max_executions': 2}, execution={
            'command': [sys.executable, str(self.script)], 'cwd': '.', 'timeout_seconds': 5,
            'inputs': [{'path': 'step.py', 'sha256': runner.digest(self.script)}],
            'outputs': ['metrics.json']})
        self.path = self.root / 'protocol.json'
        self.save()
        self.run_dir = self.root / 'runs'

    def save(self):
        self.path.write_text(json.dumps(self.protocol))

    def run_once(self):
        return runner.execute(self.path, self.run_dir)

    def test_budget_and_immutable_results(self):
        first = self.run_once()
        second = self.run_once()
        self.assertEqual(first['status'], 'completed')
        self.assertEqual(second['budget_used'], 2)
        self.assertNotEqual(first['outputs'][0]['path'], second['outputs'][0]['path'])
        for row in (first, second):
            self.assertEqual(runner.digest(row['outputs'][0]['path']), row['outputs'][0]['sha256'])
        with self.assertRaisesRegex(ValueError, 'budget exhausted'):
            self.run_once()

    def test_changed_protocol_requires_new_branch(self):
        self.run_once()
        self.protocol['hypothesis'] = 'a different question'
        self.save()
        with self.assertRaisesRegex(ValueError, 'differ'):
            self.run_once()

    def test_changed_input_is_rejected(self):
        self.script.write_text("raise RuntimeError('changed input')")
        with self.assertRaisesRegex(ValueError, 'fingerprint changed'):
            self.run_once()

    def test_process_failure_consumes_budget(self):
        self.script.write_text('raise SystemExit(7)\n')
        self.protocol['execution']['inputs'][0]['sha256'] = runner.digest(self.script)
        self.save()
        result = self.run_once()
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['exit_code'], 7)
        self.assertEqual(result['budget_used'], 1)

    def test_stale_output_cannot_make_noop_succeed(self):
        self.script.write_text('pass\n')
        self.protocol['execution']['inputs'][0]['sha256'] = runner.digest(self.script)
        self.save()
        (self.root / 'metrics.json').write_text('{"stale": true}')
        result = self.run_once()
        self.assertEqual(result['status'], 'failed')
        self.assertIn('missing or empty', result['message'])
        archived = self.run_dir / 'run-001-prior-outputs/0-metrics.json'
        self.assertEqual(json.loads(archived.read_text()), {'stale': True})

    def test_overlapping_input_output_is_rejected(self):
        self.protocol['execution']['outputs'] = ['step.py']
        self.save()
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            self.run_once()

    def test_timeout_records_failure(self):
        self.script.write_text('import time\ntime.sleep(2)\n')
        self.protocol['execution'].update(timeout_seconds=0.05)
        self.protocol['execution']['inputs'][0]['sha256'] = runner.digest(self.script)
        self.save()
        result = self.run_once()
        self.assertEqual((result['status'], result['exit_code']), ('failed', 124))


if __name__ == '__main__':
    unittest.main(verbosity=2)
