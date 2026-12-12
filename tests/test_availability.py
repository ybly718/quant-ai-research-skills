"""Calendar, independent masks and counterfactual controls for populated source panels."""
import copy
import importlib.util
from pathlib import Path
import random
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/research-experiments/scripts/audit_availability.py'
spec = importlib.util.spec_from_file_location('availability', SCRIPT)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class AvailabilityTests(unittest.TestCase):
    def test_trailing_and_interior(self):
        sample = probe.demo()
        r = probe.audit(sample)
        self.assertEqual(r['potential_future_dates'], sample['dates'][3:5])
        self.assertEqual(r['inactive_history_dates'], sample['dates'][5:])
        self.assertEqual(r['counts']['inactive_target_rows'], 2)
        self.assertEqual(r['counts']['inactive_observed_rows'], 1)
        self.assertEqual(r['counts']['matched_cells'], 3)
        self.assertEqual(r['counts']['matched_right_dependent_rows'], 2)
        self.assertEqual(r['gaps'][-1]['mode'], 'trailing')
        self.assertIsNone(r['gaps'][-1]['right'])

    def test_cross_name_deduplication_and_prefix(self):
        sample = probe.demo()
        same = copy.deepcopy(sample['series'][0])
        same['id'] = 'two'
        sample['series'].append(same)
        r = probe.audit(sample)
        self.assertEqual(r['counts']['exposed_windows'], 4)
        self.assertEqual(len(r['potential_future_dates']), 2)
        self.assertEqual(r['counts']['inactive_windows'], 2)
        self.assertEqual(len(r['inactive_history_dates']), 1)
        same['observed'][:2] = [False, False]
        r = probe.audit(sample)
        self.assertEqual(r['counts']['leading_rows'], 4)
        self.assertIsNone(r['gaps'][2]['max_error'])

    def test_flat_or_forward_fill_and_invalid_inputs(self):
        sample = probe.demo()
        s = sample['series'][0]
        s['features'] = [[1] for _ in s['features']]
        flat = probe.audit(sample)
        self.assertEqual(flat['potential_future_dates'], [])
        self.assertEqual(flat['counts']['matched_cells'], 3)
        s['features'][-2] = [7]
        self.assertEqual(probe.audit(sample)['counts']['matched_cells'], 0)
        self.assertEqual(probe.audit(sample)['potential_future_dates'], [])
        for bad in [dict(lookback=0), dict(lookback=True), dict(abs_tol=-1),
                    dict(dates=sample['dates'][::-1]), dict(series=[s, s]),
                    dict(series=[dict(s, active=[1]*6)]),
                    dict(series=[dict(s, features=[[float('nan')]]*6)]),
                    dict(series=[dict(s, observed=[False]*6)])]:
            with self.assertRaises(ValueError):
                probe.audit(dict(sample, **bad))

    def test_calendar_oracle(self):
        rng = random.Random(99)
        for width in range(1, 10):
            for _ in range(20):
                n = 16
                obs = [True]+[rng.random() > .6 for _ in range(n-2)]+[True]
                active = [rng.random() > .2 for _ in range(n)]
                s = dict(id='u', observed=obs, active=active, features=[[x, .5*x] for x in range(n)])
                dates = ['2001-09-%02d' % k for k in range(1, n+1)]
                r = probe.audit(dict(dates=dates, lookback=width, series=[s]))
                # For a line of non-zero slope, the last feature in an origin
                # has no known right endpoint if and only if it is imputed.
                self.assertEqual(r['potential_future_dates'],
                                 [dates[p] for p in range(width, n) if not obs[p-1]])
                self.assertEqual(r['inactive_history_dates'],
                                 [dates[p] for p in range(width, n) if not all(active[p-width:p])])
                self.assertEqual(r['counts']['inactive_target_rows'], active[width:].count(False))


if __name__ == '__main__':
    unittest.main()
