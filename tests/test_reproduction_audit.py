"""Run the standalone checks against controlled failures and boundary cases."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/'skills/research-experiments/scripts/audit_reproduction.py'
spec = importlib.util.spec_from_file_location('audit_reproduction', SCRIPT)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ReproductionAudit(unittest.TestCase):
    def test_protected_boundaries(self):
        arg = probe.demo()['windows']
        got = probe.windows(arg)
        self.assertEqual((got['samples'], got['validation_uses'], got['test_uses']), (8, 3, 1))
        self.assertEqual(got['distinct_protected_labels'], [7, 8, 9])
        arg.update(starts=[[0, 1, 2, 3]])
        self.assertEqual(probe.windows(arg)['validation_uses'], 0)
        arg.update(horizon=2)
        self.assertEqual(probe.windows(arg)['validation_uses'], 1)
        self.assertEqual(probe.windows(arg)['last_legal_start'], 2)
        for invalid in (-1, False, 1.2):
            with self.assertRaises(ValueError):
                probe.windows(dict(arg, starts=[[invalid]]))

    def test_ties_and_invalid_samples(self):
        self.assertEqual(probe.ranks([3, 0, 0, 2, 3]), [4.5, 1.5, 1.5, 3, 4.5])
        a = probe.demo()['ranking']
        stats = probe.daily(a['days'], a['top_k'])
        self.assertAlmostEqual(stats['spearman']['mean'], .11622776601683793)
        self.assertAlmostEqual(stats['pearson_mean_over_population_sd'], .13973274358439636)
        self.assertAlmostEqual(stats['positive']['mean'], 2/3)
        self.assertAlmostEqual(stats['nonnegative']['mean'], 5/6)
        self.assertGreater(stats['zero_padded_pearson']['mean'], stats['pearson']['mean'])
        first = a['days'][0]
        for r in first['rows']:
            r['valid'] = False
        got = probe.daily([first], 3)
        self.assertEqual(got['spearman']['n_days'], 0)
        self.assertIsNone(got['nonnegative']['mean'])
        self.assertIsNone(got['pearson_mean_over_population_sd'])

    def test_identity_detects_substitution(self):
        days = probe.demo()['ranking']['days']
        days[1]['rows'].reverse()
        days[2]['rows'][0]['id'] = 'replacement'
        out = probe.daily(days, 2)['days']
        self.assertEqual(out[0]['valid_ids_sha256'], out[1]['valid_ids_sha256'])
        self.assertEqual(out[0]['n'], out[2]['n'])
        self.assertNotEqual(out[0]['valid_ids_sha256'], out[2]['valid_ids_sha256'])

    def test_denominators_and_duplicates(self):
        rows = probe.demo()['reductions']
        out = probe.reductions(rows)
        self.assertAlmostEqual(out['mean_relative'], .5)
        self.assertAlmostEqual(out['relative_of_means'], .1)
        with self.assertRaises(ValueError):
            probe.reductions(rows+rows)
        with self.assertRaises(ValueError):
            probe.reductions([dict(rows[0], base=0)])
        days = probe.demo()['ranking']['days']
        for change in ({'p': float('nan')}, {'valid': 0}, {'id': '1'}):
            first = dict(days[0], rows=[dict(days[0]['rows'][0], **change)]+days[0]['rows'][1:])
            with self.assertRaises(ValueError):
                probe.daily([first], 2)
        with self.assertRaises(ValueError):
            probe.daily([days[1], days[1]], 2)

    def test_cli_failure_codes_and_input_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'rows.json'
            cmd = [sys.executable, '-B', str(SCRIPT), '--input', str(path), '--fail-on-overlap']
            for data, code in [(probe.demo(), 3), ({'unrecognized': 1}, 2),
                               ({'windows': dict(probe.demo()['windows'], starts=[[1]])}, 0)]:
                path.write_text(json.dumps(data))
                result = subprocess.run(cmd, text=True, capture_output=True, timeout=20)
                self.assertEqual(result.returncode, code, result.stderr)
                if code != 2:
                    report = json.loads(result.stdout)
                    self.assertEqual(report['input_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    unittest.main()
