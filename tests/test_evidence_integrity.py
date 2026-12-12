#!/usr/bin/env python3
"""Negative tests: reject damaged research evidence rather than certify science."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/quant-ai-research/scripts/check_evidence.py'
spec = importlib.util.spec_from_file_location('check_evidence', SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class EvidenceIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='research-integrity-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'source.txt').write_text('A controlled numerical fixture.\nSecond line.\n')
        (self.root / 'metrics.json').write_text('{"error": 0.00001}')
        (self.root / 'run.log').write_text('Fixture process exit code 0; no scientific claim.\n')
        self.data = {
            'schema_version': 1,
            'paper': {'title': 'Integrity test fixture', 'version': 'fixture-v1'},
            'sources': [
                {'id': 'T', 'kind': 'text', **self.record('source.txt'), 'origin': 'test fixture'},
                {'id': 'R', 'kind': 'result', **self.record('metrics.json'), 'origin': 'test fixture'},
            ],
            'claims': [
                {'id': 'C1', 'basis': 'toy', 'statement': 'Fixture value is 0.00001.',
                 'evidence': [{'source_id': 'T', 'line_start': 1, 'line_end': 1},
                              {'source_id': 'R', 'json_pointer': '/error', 'value': 0.00001}]}
            ],
            'runs': [{'id': 'fixture-run', 'command': ['unexecuted-test-record'],
                      'status': 'completed', 'exit_code': 0, 'log': 'run.log',
                      'log_sha256': checker.sha256(self.root / 'run.log'),
                      'outputs': [self.record('metrics.json')]}],
        }

    def record(self, name):
        return {'path': name, 'sha256': checker.sha256(self.root / name)}

    def check(self, data=None):
        manifest = self.root / 'evidence.json'
        manifest.write_text(json.dumps(data or self.data))
        return checker.validate(manifest)

    def reject(self, data, fragment):
        result = self.check(data)
        self.assertEqual(result['status'], 'failed')
        self.assertTrue(any(fragment in item for item in result['errors']), result)

    def test_valid_integrity_is_not_scientific_certification(self):
        result = self.check()
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['scope'], 'integrity_only')
        self.assertTrue(result['warnings'])

    def test_source_replaced(self):
        (self.root / 'source.txt').write_text('A different source.\n')
        self.reject(self.data, 'SHA-256 mismatch')

    def test_missing_evidence_target(self):
        bad = copy.deepcopy(self.data)
        bad['claims'][0]['evidence'][0]['source_id'] = 'DOES_NOT_EXIST'
        self.reject(bad, 'unknown source')

    def test_line_locator_out_of_bounds(self):
        bad = copy.deepcopy(self.data)
        bad['claims'][0]['evidence'][0]['line_end'] = 999
        self.reject(bad, 'line range')

    def test_result_changed_even_with_updated_file_fingerprint(self):
        (self.root / 'metrics.json').write_text('{"error": 0.9}')
        bad = copy.deepcopy(self.data)
        bad['sources'][1].update(self.record('metrics.json'))
        bad['runs'][0]['outputs'] = [self.record('metrics.json')]
        self.reject(bad, 'differs from result')

    def test_failed_process_labeled_completed(self):
        bad = copy.deepcopy(self.data)
        bad['runs'][0]['exit_code'] = 1
        self.reject(bad, 'exit_code 0')

    def test_run_needs_actual_log(self):
        bad = copy.deepcopy(self.data)
        bad['runs'][0]['log'] = 'missing.log'
        self.reject(bad, 'missing or empty')

    def test_author_source_needs_pinned_commit(self):
        bad = copy.deepcopy(self.data)
        bad['sources'][0].update(kind='code', repository='fixture/repository', commit='main')
        self.reject(bad, '40-character commit')

    def test_protocol_changed_after_execution(self):
        protocol = {k: 'test fixture' for k in ('question', 'hypothesis', 'falsification', 'data', 'comparison', 'metrics', 'budget', 'stop_rule', 'feedback_scope')}
        (self.root / 'protocol.json').write_text(json.dumps(protocol))
        bad = copy.deepcopy(self.data)
        bad['protocol'] = self.record('protocol.json')
        bad['runs'][0]['protocol_sha256'] = '0' * 64
        self.reject(bad, 'protocol fingerprint')

    def test_downstream_completion_requires_completed_dependency(self):
        workflow = {'stages': [
            {'id': 'experiment', 'status': 'running', 'depends_on': [], 'artifacts': []},
            {'id': 'analysis', 'status': 'completed', 'depends_on': ['experiment'],
             'artifacts': [self.record('metrics.json')]}]}
        (self.root / 'workflow.json').write_text(json.dumps(workflow))
        bad = copy.deepcopy(self.data)
        bad['workflow'] = self.record('workflow.json')
        self.reject(bad, 'dependency is not completed')

    def test_pdf_page_locator_out_of_bounds(self):
        import fitz
        with fitz.open() as doc:
            doc.new_page()
            doc.save(self.root / 'fixture.pdf')
        bad = copy.deepcopy(self.data)
        bad['sources'].append({'id': 'P', 'kind': 'pdf', **self.record('fixture.pdf'),
                               'pages': 1, 'origin': 'generated integrity fixture'})
        bad['claims'][0]['evidence'].append({'source_id': 'P', 'page': 2, 'label': 'out-of-bounds fixture'})
        self.reject(bad, 'PDF page out of range')

    def test_completed_stage_cycle_is_rejected(self):
        workflow = {'stages': [
            {'id': 'a', 'status': 'completed', 'depends_on': ['b'], 'artifacts': [self.record('metrics.json')]},
            {'id': 'b', 'status': 'completed', 'depends_on': ['a'], 'artifacts': [self.record('metrics.json')]}]}
        (self.root / 'workflow.json').write_text(json.dumps(workflow))
        bad = copy.deepcopy(self.data)
        bad['workflow'] = self.record('workflow.json')
        self.reject(bad, 'dependency cycle')

    def test_duplicate_stage_identity_is_rejected(self):
        workflow = {'stages': [{'id': 'a', 'status': 'planned'}, {'id': 'a', 'status': 'planned'}]}
        (self.root / 'workflow.json').write_text(json.dumps(workflow))
        bad = copy.deepcopy(self.data)
        bad['workflow'] = self.record('workflow.json')
        self.reject(bad, 'unique')


if __name__ == '__main__':
    unittest.main(verbosity=2)
