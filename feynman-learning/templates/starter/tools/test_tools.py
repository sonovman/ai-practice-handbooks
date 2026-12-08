#!/usr/bin/env python3
"""핸드북 50 도구 시험 — python tools/test_tools.py (표준 라이브러리 unittest)."""
import datetime as dt
import io
import shutil
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import build_upload  # noqa: E402
import jargon_check  # noqa: E402
import note_check  # noqa: E402
import review_plan  # noqa: E402

GOOD_NOTE = """# 파인만 노트 — 토큰
## 1. 개념과 목표
- 주제: LLM의 토큰
- 왜 배우나(쓸 곳): 요금과 길이 제한 이해
- 적합성: 원리 이해형
## 2. 백지 설명
AI가 글자를 조각내서 읽는다고 들었다. 왜 조각내는지는 모른다.
## 3. 막힌 곳
- 왜 글자 하나씩이 아니라 조각으로 나누나
- 한국어는 왜 더 많이 드나
## 4. 출처로 돌아가 확인한 것
- 자주 나오는 글자 묶음을 한 조각으로 정해 두면 계산이 줄어든다 (공식 문서 토큰 설명)
- 조각 사전이 영어 글에 많이 맞춰져 있으면 한국어는 더 잘게 쪼개진다 (같은 문서)
## 5. 다시 쓴 설명
AI는 글을 작은 조각으로 나눠 읽는다. 이 조각을 토큰이라고 부른다. 즉 AI가 세는 글자 묶음이다.
자주 쓰는 묶음은 한 조각이라서 빨리 읽는다. 드문 말은 여러 조각으로 쪼개진다.
## 6. 비유와 그 한계
- 비유: 레고 블록. 자주 쓰는 모양은 큰 블록 하나로 있다.
- 이 비유가 틀리는 지점: 블록 모양은 사람이 아니라 많은 글을 보고 정해진다.
## 7. 한 장 대본
AI는 글을 조각으로 나눠 읽고, 그 조각 수로 길이와 요금을 셉니다. 자주 쓰는 말은 큰 조각 하나라 싸고, 드문 말은 잘게 쪼개져 비쌉니다.
## 8. 복습과 전달
- 설명해 볼 사람: 팀 동료
- 받은 질문과 고친 점: 숫자는 어떻게 쪼개지나 → 자료 확인 예정
"""


class JargonTest(unittest.TestCase):
    def test_unexplained_terms_found(self):
        r = jargon_check.check("모델은 Transformer 구조로 임베딩을 만든다.", ["임베딩"])
        terms = {x["term"] for x in r["terms"]}
        self.assertIn("임베딩", terms)
        self.assertIn("Transformer", terms)
        self.assertEqual(r["verdict"], "다듬기")

    def test_explained_term_passes(self):
        r = jargon_check.check("임베딩이란 낱말을 숫자 목록으로 바꾼 것이다.", ["임베딩"])
        self.assertEqual(r["terms"], [])

    def test_parenthesis_explanation(self):
        r = jargon_check.check("토큰(AI가 세는 글자 묶음)이 많으면 비싸다.", ["토큰"])
        self.assertEqual(r["terms"], [])

    def test_next_sentence_explains(self):
        r = jargon_check.check("이것을 임베딩이라 한다. 즉 낱말을 숫자로 바꾼 것이다.", ["임베딩"])
        self.assertEqual(r["terms"], [])
        r2 = jargon_check.check("작은 조각을 토큰이라고 부른다.", ["토큰"])
        self.assertEqual(r2["terms"], [])

    def test_term_reported_once(self):
        r = jargon_check.check("토큰이 많다. 토큰이 비싸다.", ["토큰"])
        self.assertEqual(len(r["terms"]), 1)

    def test_long_sentence(self):
        s = "가" * 61 + "다."
        r = jargon_check.check(s, max_len=60)
        self.assertEqual(len(r["long"]), 1)
        r2 = jargon_check.check(s, max_len=80)
        self.assertEqual(r2["long"], [])

    def test_vague_words(self):
        r = jargon_check.check("뭔가 일종의 규칙이 있다고 한다. 아마 그렇다.")
        words = [w for x in r["vague"] for w in x["words"]]
        self.assertIn("뭔가", words)
        self.assertIn("일종의", words)

    def test_hedges_and_single_deung(self):
        r = jargon_check.check("요금 등이 토큰으로 정해진다고 한다. 더 많은 것 같다. 등산을 간다.")
        words = [w for x in r["vague"] for w in x["words"]]
        self.assertIn("등", words)
        self.assertIn("다고 한다", words)
        self.assertIn("것 같", words)
        self.assertEqual(sum(1 for x in r["vague"] if "등산" in x["sentence"]), 0)

    def test_copied_from_source(self):
        src = "토큰은 언어 모델이 텍스트를 처리하는 기본 단위로서 단어보다 작은 조각이다."
        mine = "내가 보기에 토큰은 언어 모델이 텍스트를 처리하는 기본 단위로서 중요하다."
        spans = jargon_check.copied_spans(mine, src)
        self.assertTrue(spans and len(spans[0]) >= 15)
        r = jargon_check.check(mine, source=src)
        self.assertEqual(r["verdict"], "다듬기")

    def test_no_copy_when_rewritten(self):
        src = "토큰은 언어 모델이 텍스트를 처리하는 기본 단위다."
        mine = "AI는 글을 작은 조각으로 나눠 읽는다."
        self.assertEqual(jargon_check.copied_spans(mine, src), [])

    def test_clean_text_passes(self):
        r = jargon_check.check("AI는 글을 작은 조각으로 나눠 읽는다. 자주 쓰는 말은 한 조각이다.")
        self.assertEqual(r["verdict"], "통과")

    def test_markdown_headings_ignored(self):
        sents = jargon_check.split_sentences("# 제목\n- 첫 문장이다.\n> 인용이다.")
        self.assertEqual(sents, ["첫 문장이다.", "인용이다."])

    def test_cli_report_and_strict(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text("Transformer 구조다.", encoding="utf-8")
            rep = Path(d) / "out" / "r.md"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(jargon_check.main([str(p), "--report", str(rep)]), 0)
                self.assertEqual(jargon_check.main([str(p), "--strict"]), 1)
            self.assertIn("다듬기", rep.read_text(encoding="utf-8"))

    def test_cp949_input(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.txt"
            p.write_bytes("한글 설명이다.".encode("cp949"))
            self.assertEqual(jargon_check.read_text(p), "한글 설명이다.")


class NoteTest(unittest.TestCase):
    def test_good_note(self):
        r = note_check.check(GOOD_NOTE)
        self.assertEqual(r["problems"], [], r["problems"])
        self.assertEqual((r["gaps"], r["checks"]), (2, 2))

    def test_template_is_blank(self):
        text = (ROOT / "notes" / "feynman-note.md").read_text(encoding="utf-8")
        r = note_check.check(text)
        blanks = [p for p in r["problems"] if p.startswith("빈칸")]
        self.assertGreaterEqual(len(blanks), 7)

    def test_unchecked_gap(self):
        text = GOOD_NOTE.replace("- 조각 사전이 영어 글에 많이 맞춰져 있으면 한국어는 더 잘게 쪼개진다 (같은 문서)\n", "")
        r = note_check.check(text)
        self.assertTrue(any("확인 안 된 빈틈" in p for p in r["problems"]))

    def test_script_too_long(self):
        r = note_check.check(GOOD_NOTE, script_max=30)
        self.assertTrue(any("대본이 김" in p for p in r["problems"]))

    def test_missing_heading(self):
        text = GOOD_NOTE.split("## 8.")[0]
        r = note_check.check(text)
        self.assertTrue(any("제목 없음: ## 8." in p for p in r["problems"]))

    def test_rewritten_explanation_jargon(self):
        text = GOOD_NOTE.replace("이 조각을 토큰이라고 부른다. 즉 AI가 세는 글자 묶음이다.", "BPE 토크나이저가 쪼갠다.")
        r = note_check.check(text)
        self.assertTrue(any("다시 쓴 설명 다듬기" in p for p in r["problems"]))

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "g.md"
            good.write_text(GOOD_NOTE, encoding="utf-8")
            tmpl = ROOT / "notes" / "feynman-note.md"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(note_check.main([str(good)]), 0)
                self.assertEqual(note_check.main([str(tmpl)]), 1)


class ReviewTest(unittest.TestCase):
    def test_default_dates(self):
        rows = review_plan.plan("토큰", dt.date(2026, 12, 8))
        self.assertEqual([r["date"].isoformat() for r in rows],
                         ["2026-12-09", "2026-12-11", "2026-12-15", "2026-12-22", "2027-01-07", "2027-03-08"])

    def test_parse_intervals(self):
        self.assertEqual(review_plan.parse_intervals("7, 1,3,3"), [1, 3, 7])
        with self.assertRaises(ValueError):
            review_plan.parse_intervals("0,3")
        with self.assertRaises(ValueError):
            review_plan.parse_intervals(" , ")

    def test_ics_format(self):
        rows = review_plan.plan("LLM의 토큰, 그리고; 요금", dt.date(2026, 12, 8), [1, 3])
        ics = review_plan.to_ics("LLM의 토큰, 그리고; 요금", rows, stamp="20261208T000000Z")
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 2)
        self.assertIn("DTSTART;VALUE=DATE:20261209", ics)
        self.assertIn("DTEND;VALUE=DATE:20261210", ics)
        self.assertIn("\\,", ics)
        self.assertIn("\\;", ics)
        for line in ics.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)

    def test_cli_writes_files(self):
        with tempfile.TemporaryDirectory() as d:
            md, ics = Path(d) / "p.md", Path(d) / "p.ics"
            with redirect_stdout(io.StringIO()):
                review_plan.main(["토큰", "--start", "2026-12-08", "--md", str(md), "--ics", str(ics)])
            self.assertIn("2026-12-09", md.read_text(encoding="utf-8"))
            self.assertIn(b"END:VCALENDAR\r\n", ics.read_bytes())


class UploadTest(unittest.TestCase):
    def test_skill_lint_ok(self):
        skill = ROOT / ".agents" / "skills" / "feynman-coach" / "SKILL.md"
        self.assertEqual(build_upload.lint_skill(skill), [])

    def test_lint_catches_long_description(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "my-skill" / "SKILL.md"
            p.parent.mkdir()
            p.write_text("---\nname: other\ndescription: " + "가" * 201 + "\n---\n본문\n", encoding="utf-8")
            errs = build_upload.lint_skill(p)
            self.assertTrue(any("폴더 이름" in e for e in errs))
            self.assertTrue(any("200자" in e for e in errs))

    def test_build_three_forms(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "dist"
            build_upload.build(ROOT, out)
            with zipfile.ZipFile(out / "feynman-coach.zip") as z:
                names = z.namelist()
                self.assertIn("feynman-coach/SKILL.md", names)
                self.assertIn("feynman-coach/references/feynman-note.md", names)
            with zipfile.ZipFile(out / "feynman-coach-flat.zip") as z:
                self.assertIn("SKILL.md", z.namelist())
            self.assertTrue((out / "feynman-coach" / "references" / "gap-questions.md").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=1)
