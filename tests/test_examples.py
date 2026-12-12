import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('bounded_demo', ROOT / 'examples/bounded-experiment/run_demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class BoundedExample(unittest.TestCase):
    def test_actual_subprocess_retains_falsification_and_execution_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary) / 'run'
            result = demo.run(work)
            values = result['metrics']
            self.assertEqual(result['execution']['status'], 'completed')
            self.assertEqual(values['grid_points'], 1001)
            self.assertEqual(values['feasible_points'], 417)
            self.assertAlmostEqual(values['baseline']['weight_a'], 0.560, places=12)
            self.assertAlmostEqual(values['cvar_cap']['weight_a'], 0.416, places=12)
            self.assertAlmostEqual(values['cvar_cap']['training_replay_cvar95'], 0.04992, places=12)
            self.assertAlmostEqual(values['cvar_cap']['reverse_stress_cvar95'], 0.07008, places=12)
            self.assertFalse(values['hypothesis_supported'])
            self.assertTrue((work / 'run/runs.jsonl').is_file())
            self.assertTrue((work / 'run/run-001.log').is_file())
            with self.assertRaisesRegex(ValueError, 'empty work directory'):
                demo.run(work)
