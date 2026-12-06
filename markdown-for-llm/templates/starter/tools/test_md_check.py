"""python -m unittest discover -s tools -p "test_*.py" """
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import md_check  # noqa: E402

GOOD = """# 보고서

## 1. 집행
| 항목 | 예산(만 원) | 집행률 |
| --- | --- | --- |
| 국내 출원 | 4,800 | 82.5% |
| 합계 | 18,200 | 79.1% |
"""


def levels(text):
    return [lv for lv, _ in md_check.check_text("x.md", text)["issues"]]


class T(unittest.TestCase):
    def test_good_passes(self):
        self.assertEqual(levels(GOOD), [])

    def test_empty_is_stop(self):
        self.assertIn("멈춤", levels(""))

    def test_page_markers_only_is_stop(self):
        self.assertIn("멈춤", levels("## Page 1\n\n## Page 2\n"))

    def test_no_heading(self):
        r = md_check.check_text("x.md", GOOD.replace("# ", ""))
        self.assertTrue(any("제목" in m for _, m in r["issues"]))

    def test_table_width_mismatch(self):
        bad = GOOD.replace("| 합계 | 18,200 | 79.1% |", "| 합계 | 18,200 |")
        r = md_check.check_text("x.md", bad)
        self.assertTrue(any("칸 수" in m for _, m in r["issues"]))

    def test_empty_header_row(self):
        t = "# t\n|  |  |\n| --- | --- |\n| 항목 | 값 |\n| a | 1 |\n"
        r = md_check.check_text("x.md", t)
        self.assertTrue(any("머리줄" in m for _, m in r["issues"]))

    def test_image_and_broken_char(self):
        t = "# t\n본문입니다 충분히 긴 문장을 하나 넣어 둡니다 마흔 글자를 넘기기 위해서입니다.\n![](data:image/png;base64...)\n깨짐�"
        msgs = " ".join(m for _, m in md_check.check_text("x.md", t)["issues"])
        self.assertIn("그림 1개", msgs)
        self.assertIn("깨진 글자", msgs)

    def test_repeated_lines(self):
        t = "# t\n" + "\n".join(["회사 대외비 문서", "본문 문장이 이어집니다 마흔 글자를 넘기는 문장입니다."] * 4)
        msgs = " ".join(m for _, m in md_check.check_text("x.md", t)["issues"])
        self.assertIn("반복", msgs)

    def test_numbers_extracted(self):
        rows = md_check.extract_numbers("x.md", GOOD + "\n작성 2026. 7. 1.\n")
        vals = [r[2] for r in rows]
        self.assertIn("4,800", vals)
        self.assertIn("79.1%", vals)
        self.assertTrue(any(r[3] == "날짜" for r in rows))
        self.assertNotIn("1", vals)  # '## 1.' 같은 목록 번호는 뺀다

    def test_token_estimate_rough(self):
        self.assertGreater(md_check.estimate_tokens("가" * 100), 60)
        self.assertLess(md_check.estimate_tokens("word " * 100), 200)

    def test_cli_exit_codes_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.md").write_text(GOOD, encoding="utf-8")
            csvp = Path(d, "n.csv")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(md_check.run([d, "--numbers", str(csvp)]), 0)
            self.assertIn("원본과 일치", csvp.read_text(encoding="utf-8-sig"))
            Path(d, "b.md").write_text("", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(md_check.run([d]), 1)


if __name__ == "__main__":
    unittest.main()
