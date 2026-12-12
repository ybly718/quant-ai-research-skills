import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portable_install', ROOT / 'scripts/install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class Installation(unittest.TestCase):
    def test_selective_library_install_leaves_personal_packages_alone(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            personal = target / installer.PACKAGES[0]
            personal.mkdir()
            (personal / "SKILL.md").write_text("personal")
            result = installer.install(target, only="research-library")
            self.assertEqual([item["skill"] for item in result["packages"]], ["research-library"])
            self.assertEqual((personal / "SKILL.md").read_text(), "personal")
            self.assertEqual(len(list(target.iterdir())), 2)
            with self.assertRaisesRegex(ValueError, "Unknown package"):
                installer.install(target, only="../outside")

    def test_install_is_hash_identical_and_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'skills'
            plan = installer.install(target, dry_run=True)
            self.assertFalse(target.exists())
            self.assertTrue(all(p['action'] == 'install' for p in plan['packages']))
            installer.install(target)
            for name in installer.PACKAGES:
                self.assertEqual(installer.manifest(target / name), installer.manifest(ROOT / 'skills' / name))
            self.assertTrue(all(p['action'] == 'unchanged' for p in installer.install(target)['packages']))

    def test_unknown_personal_edits_stop_preflight_without_partial_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            name = installer.PACKAGES[-1]
            (target / name).mkdir()
            personal = target / name / 'SKILL.md'
            personal.write_text('Personal changes must survive.\n')
            with self.assertRaisesRegex(ValueError, 'differs'):
                installer.install(target)
            self.assertEqual(personal.read_text(), 'Personal changes must survive.\n')
            self.assertFalse((target / installer.PACKAGES[0]).exists())
