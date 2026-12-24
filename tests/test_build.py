"""Offline tests. No Codex installation or network required."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "paper-steps"
BUILD = SKILL / "scripts" / "build.py"


class BuildTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.assets = self.root / "paper"
        shutil.copytree(SKILL / "assets", self.assets)
        self.story = self.assets / "example.json"
        self.data = json.loads(self.story.read_text(encoding="utf-8"))
        self.target = self.root / "slides.html"

    def build(self, *, should_pass=True):
        self.story.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        cmd = [sys.executable, str(BUILD), str(self.story), str(self.target)]
        result = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, should_pass, result.stderr)
        return result

    def test_offline_example(self):
        self.build()
        doc = self.target.read_text(encoding="utf-8")
        board, _ = json.JSONDecoder().raw_decode(doc.split("const deck=", 1)[1])
        self.assertEqual(len(board["slides"]), 6)
        self.assertEqual(len(board["images"]), 3)
        self.assertEqual(len(board["slides"][1]["captions"]), 3)
        for name, image in board["images"].items():
            self.assertEqual(base64.b64decode(image["data"]), (self.assets / name).read_bytes())
        self.assertIn("img-src data:", doc)
        self.assertNotIn("<script src=", doc)
        self.assertFalse(list(self.root.rglob("*.pptx")))

    def test_notes_cannot_break_out_of_script(self):
        note = "</script><script>alert(1)</script>"
        self.data["slides"][0]["notes"] = [note]
        self.build()
        self.assertNotIn(note, self.target.read_text(encoding="utf-8"))

    def test_no_overwrite(self):
        self.target.write_bytes(b"keep")
        self.build(should_pass=False)
        self.assertEqual(self.target.read_bytes(), b"keep")

    def test_image_cannot_escape_story_directory(self):
        shutil.copyfile(self.assets / "visibility.png", self.root / "outside.png")
        self.data["slides"][1]["image"] = "../outside.png"
        self.build(should_pass=False)
        self.assertFalse(self.target.exists())

    def test_out_of_bounds_highlight(self):
        self.data["slides"][1]["steps"][0]["box"] = [0.8, 0.2, 0.5, 0.5]
        self.build(should_pass=False)
        self.assertFalse(self.target.exists())

    def test_bar_scale_covers_all_values(self):
        self.data["slides"][4]["max"] = 10
        self.build(should_pass=False)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
