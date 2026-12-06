import io
import shutil
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_upload  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name, "starter")
        shutil.copytree(ROOT / ".agents", self.root / ".agents")
        shutil.copytree(ROOT / "tools", self.root / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        self.out = Path(self.tmp.name, "upload")

    def tearDown(self):
        self.tmp.cleanup()

    def build(self):
        with redirect_stdout(io.StringIO()):
            return build_upload.run(["--out", str(self.out)], root=self.root)

    def test_real_skill_is_valid(self):
        self.assertEqual(build_upload.validate(ROOT / ".agents" / "skills" / "md-convert"), [])

    def test_builds_three_forms(self):
        self.assertEqual(self.build(), 0)
        with zipfile.ZipFile(self.out / "md-convert.zip") as z:
            names = z.namelist()
            self.assertIn("md-convert/SKILL.md", names)
            self.assertIn("md-convert/scripts/md_check.py", names)
        with zipfile.ZipFile(self.out / "md-convert-flat.zip") as z:
            self.assertIn("SKILL.md", z.namelist())
        self.assertTrue((self.out / "md-convert" / "references" / "ocr.md").exists())
        # Claude Code용 사본이 같아야 한다
        a = (self.root / ".agents/skills/md-convert/SKILL.md").read_bytes()
        b = (self.root / ".claude/skills/md-convert/SKILL.md").read_bytes()
        self.assertEqual(a, b)
        # 스킬 안 점검 스크립트 = tools 원본
        self.assertEqual((self.root / "tools/md_check.py").read_bytes(),
                         (self.root / ".agents/skills/md-convert/scripts/md_check.py").read_bytes())

    def test_rejects_bad_name_and_long_description(self):
        f = self.root / ".agents/skills/md-convert/SKILL.md"
        t = f.read_text(encoding="utf-8")
        f.write_text(t.replace("name: md-convert", "name: MD_Convert"), encoding="utf-8")
        self.assertEqual(self.build(), 1)
        f.write_text(t.replace("description: ", "description: " + "가" * 200), encoding="utf-8")
        self.assertEqual(self.build(), 1)


if __name__ == "__main__":
    unittest.main()
