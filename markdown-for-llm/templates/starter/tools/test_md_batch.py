import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import md_batch  # noqa: E402

# 가짜 변환기: "<입력> -o <출력>" 을 받아 입력 이름을 담은 .md를 쓴다. 이름에 'fail' 이 있으면 실패.
FAKE = r'''
import sys
src, out = sys.argv[1], sys.argv[3]
if "fail" in src:
    sys.stderr.write("PdfConverter threw MissingDependencyException\n"); sys.exit(1)
if "scan" in src:
    open(out, "w", encoding="utf-8").close(); sys.exit(0)
open(out, "w", encoding="utf-8").write("# " + src)
'''


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.src = self.d / "in"
        (self.src / "sub").mkdir(parents=True)
        for n in ["report.pdf", "report.docx", "회의 자료 2026.pdf", "sub/budget.xlsx", "fail.pdf",
                  "scan.pdf", "note.png", "~$temp.docx"]:
            (self.src / n).write_bytes(b"x")
        self.fake = self.d / "fake.py"
        self.fake.write_text(FAKE, encoding="utf-8")
        self.out = self.d / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def go(self, *extra):
        args = ["--in", str(self.src), "--out", str(self.out), "--cmd", sys.executable,
                "--cmd-arg", str(self.fake), *extra]
        with redirect_stdout(io.StringIO()) as buf:
            code = md_batch.run(args)
        return code, buf.getvalue()

    def test_refuses_out_inside_in(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(md_batch.run(["--in", str(self.src), "--out", str(self.src / "out")]), 2)
            self.assertEqual(md_batch.run(["--in", str(self.src), "--out", str(self.src)]), 2)

    def test_converts_mirrors_and_logs(self):
        code, _ = self.go()
        self.assertEqual(code, 1)  # fail.pdf 하나 실패
        self.assertTrue((self.out / "report.pdf.md").exists())
        self.assertTrue((self.out / "report.docx.md").exists())  # 이름 충돌 없음
        self.assertTrue((self.out / "회의 자료 2026.pdf.md").exists())  # 띄어쓰기 이름
        self.assertTrue((self.out / "sub" / "budget.xlsx.md").exists())  # 하위 폴더 유지
        self.assertFalse((self.out / "note.png.md").exists())  # 대상 확장자 아님
        self.assertFalse((self.out / "~$temp.docx.md").exists())  # 오피스 임시 파일 제외
        with open(self.out / "_convert_log.csv", encoding="utf-8-sig") as fh:
            rows = list(csv.reader(fh))
        status = {Path(r[0]).name: r[2] for r in rows[1:]}
        self.assertEqual(status["fail.pdf"], "실패")
        self.assertIn("스캔", status["scan.pdf"])
        self.assertEqual(sorted(p.name for p in self.src.iterdir())[0], "fail.pdf")  # 원본 그대로

    def test_skip_then_overwrite(self):
        self.go()
        (self.out / "report.pdf.md").write_text("사람이 고친 내용", encoding="utf-8")
        self.go()
        self.assertEqual((self.out / "report.pdf.md").read_text(encoding="utf-8"), "사람이 고친 내용")
        self.go("--overwrite")
        self.assertNotEqual((self.out / "report.pdf.md").read_text(encoding="utf-8"), "사람이 고친 내용")

    def test_ext_filter(self):
        self.go("--ext", "xlsx")
        self.assertTrue((self.out / "sub" / "budget.xlsx.md").exists())
        self.assertFalse((self.out / "report.pdf.md").exists())

    def test_missing_command(self):
        with redirect_stdout(io.StringIO()):
            code = md_batch.run(["--in", str(self.src), "--out", str(self.out), "--cmd", "no-such-markitdown-xyz"])
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()
