import importlib.util
from pathlib import Path
import tempfile
import shutil
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('score_reproduction', ROOT / 'benchmarks/reproduce_scores.py')
scores = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scores)


class HistoricalScores(unittest.TestCase):
    def test_first_judgments_reproduce_published_primary_totals(self):
        result = scores.reproduce()
        scores.check(result)
        self.assertEqual((result['anonymous_views'], result['view_ratings'], result['item_ratings']), (290, 580, 2920))
        self.assertEqual(result['conditions']['full']['normalized_mean'], 90.8)
        self.assertEqual(result['conditions']['baseline']['normalized_mean'], 84.4)
        self.assertEqual(result['comparisons']['full-minus-baseline:overall']['wins'], 10)

    def test_modified_first_score_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'v1'
            shutil.copytree(scores.ROOT, destination)
            path = destination / 'scores/J1/P01.json'
            path.write_text(path.read_text() + '\n')
            with self.assertRaisesRegex(ValueError, 'Frozen data hash changed'):
                scores.reproduce(destination)
