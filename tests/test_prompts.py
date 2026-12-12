"""Check that the offline copy surface stays in sync with published skill entry points."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_prompt_guide as guide


class PromptGuide(unittest.TestCase):
    def test_all_eleven_blocks_match_the_guide_exactly(self):
        source = guide.SOURCE.read_text(encoding="utf-8")
        md = re.findall(r"\x60{3}text\n(.*?)\n\x60{3}", source, re.S)
        self.assertEqual(len(md), 11)
        page = guide.render()
        data = json.loads(re.search(r'id="prompts">(.*?)</script>', page, re.S)[1])
        self.assertEqual(md, [e["text"] for e in data])
        self.assertEqual(len({e["id"] for e in data}), 11)
        self.assertEqual(sum(e["group"] == "组合流程" for e in data), 3)
        self.assertEqual({e["skill"][1:] for e in data}, {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")})
        self.assertNotIn("<script src=", page)

    def test_invalid_skill_is_rejected(self):
        source = guide.SOURCE.read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            guide.parse(source.replace("$research-library", "$missing"))

    def test_cli_portable_and_preserves_existing_work(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "test space" / "科研速查.html"
            cmd = [sys.executable, "-B", str(guide.__file__), "--output", str(target)]
            for _ in range(2):
                subprocess.run(cmd, cwd=tmp, check=True, capture_output=True)
            self.assertEqual(target.read_text(encoding="utf-8"), guide.render())
            target.write_text("manual edit", encoding="utf-8")
            self.assertNotEqual(subprocess.run(cmd, cwd=tmp, capture_output=True).returncode, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), "manual edit")
