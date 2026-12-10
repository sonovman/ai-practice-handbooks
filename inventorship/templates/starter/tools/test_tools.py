#!/usr/bin/env python3
"""핸드북 52 도구 시험.  python tools/test_tools.py"""
import csv
import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_upload  # noqa: E402
import disclosure_interview as di  # noqa: E402
import inventorship_ledger as led  # noqa: E402

H = led.COLUMNS


def write_ledger(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(H)
        for r in rows:
            w.writerow(r)


def row(right="특허", eid="E1", el="나선형 브러시", kind="핵심", known="아니오", who="A", org="사내", typ="착상", collab="예", ev="회의록", memo=""):
    return [right, eid, el, kind, known, who, org, typ, collab, ev, memo]


def run_ledger(rows, *extra):
    tmp = tempfile.mkdtemp()
    p = Path(tmp) / "l.csv"
    write_ledger(p, rows)
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = led.main([str(p)] + list(extra))
    return code, out.getvalue(), err.getvalue(), tmp


def analyze(rows):
    tmp = tempfile.mkdtemp()
    p = Path(tmp) / "l.csv"
    write_ledger(p, rows)
    rs, errs = led.read_ledger(p)
    assert not errs, errs
    return led.analyze(rs)


class LedgerTests(unittest.TestCase):
    def test_single_inventor(self):
        r = analyze([row(), row(who="B", typ="지시구현")])
        self.assertIn("단독 발명 후보: A", r["특허"]["verdict"])
        self.assertEqual(r["특허"]["people"]["B"]["결론"], "비발명자")

    def test_joint_inventors(self):
        r = analyze([row(), row(eid="E2", el="제어", who="B")])
        self.assertIn("공동발명 후보: A, B", r["특허"]["verdict"])

    def test_goal_and_management_not_inventor(self):
        r = analyze([row(), row(who="팀장", typ="목표제시"), row(who="임원", typ="관리"), row(who="투자", typ="지원")])
        for n in ("팀장", "임원", "투자"):
            self.assertEqual(r["특허"]["people"][n]["결론"], "비발명자")

    def test_known_element_not_inventor(self):
        r = analyze([row(), row(eid="E4", el="분리형 손잡이", kind="부가", known="예", who="C")])
        self.assertEqual(r["특허"]["people"]["C"]["결론"], "비발명자")

    def test_dependent_element_counts(self):
        r = analyze([row(), row(eid="E3", el="리브", kind="부가", who="D", org="외부")])
        self.assertIn("D", r["특허"]["candidates"])

    def test_alternative_is_borderline(self):
        r = analyze([row(), row(eid="E2", kind="대안", who="H", typ="착상")])
        self.assertEqual(r["특허"]["people"]["H"]["결론"], "검토 필요")
        r2 = analyze([row(), row(who="H", typ="대안언급")])
        self.assertEqual(r2["특허"]["people"]["H"]["결론"], "검토 필요")

    def test_deleted_claim_excluded(self):
        r = analyze([row(), row(eid="C9", kind="삭제", who="C")])
        self.assertEqual(r["특허"]["people"]["C"]["결론"], "비발명자")
        self.assertEqual(r["특허"]["people"]["C"]["rows"][0]["_verdict"], "제외")

    def test_ai_is_error(self):
        r = analyze([row(), row(eid="E2", who="ChatGPT", org="도구", typ="AI출력")])
        self.assertEqual(r["특허"]["people"]["ChatGPT"]["결론"], "오류")
        self.assertTrue(any(f.startswith("[오류]") for f in r["특허"]["flags"]))

    def test_ai_name_with_conception_type_still_error(self):
        r = analyze([row(who="Claude", typ="착상")])
        self.assertEqual(r["특허"]["people"]["Claude"]["결론"], "오류")

    def test_core_without_conceiver_flag(self):
        r = analyze([row(), row(eid="E3", el="리브", who="A", typ="목표제시")])
        self.assertTrue(any("E3" in f and f.startswith("[확인]") for f in r["특허"]["flags"]))

    def test_outsider_flag(self):
        r = analyze([row(who="Q사", org="외부")])
        self.assertTrue(any(f.startswith("[위험]") for f in r["특허"]["flags"]))
        r2 = analyze([row(who="Q사", org="외부(양도계약)")])
        self.assertFalse(any(f.startswith("[위험]") for f in r2["특허"]["flags"]))

    def test_missing_evidence_flag(self):
        r = analyze([row(ev="")])
        self.assertTrue(any(f.startswith("[증거]") for f in r["특허"]["flags"]))

    def test_no_collaboration_flag(self):
        r = analyze([row(), row(eid="E2", who="B", collab="아니오")])
        self.assertTrue(any(f.startswith("[협업]") for f in r["특허"]["flags"]))

    def test_habit_basis_flag(self):
        r = analyze([row(who="팀장", memo="팀장이라 첫 번째로 기재")])
        self.assertTrue(any(f.startswith("[근거]") for f in r["특허"]["flags"]))

    def test_rights_judged_separately(self):
        r = analyze([row(), row(right="디자인", eid="D1", el="실루엣", who="E", typ="디자인착상")])
        self.assertIn("A", r["특허"]["candidates"])
        self.assertNotIn("E", r["특허"]["candidates"])
        self.assertIn("단독 창작 후보: E", r["디자인"]["verdict"])

    def test_design_typical_modification(self):
        r = analyze([row(right="디자인", eid="D1", who="E", typ="디자인착상"), row(right="디자인", eid="D1", who="R", org="외부", typ="통상변형")])
        self.assertEqual(r["디자인"]["people"]["R"]["결론"], "비창작자")

    def test_design_direction_counts(self):
        r = analyze([row(right="디자인", eid="D1", who="E", typ="디자인착상"), row(right="디자인", eid="D2", who="P", typ="디자인화")])
        self.assertIn("P", r["디자인"]["candidates"])

    def test_cross_right_mismatch_is_borderline(self):
        r = analyze([row(), row(who="E", typ="디자인착상")])
        self.assertEqual(r["특허"]["people"]["E"]["결론"], "검토 필요")
        r2 = analyze([row(right="디자인", eid="D1", who="E", typ="디자인착상"), row(right="디자인", eid="D1", who="M", typ="착상")])
        self.assertEqual(r2["디자인"]["people"]["M"]["결론"], "검토 필요")

    def test_experiment_note(self):
        r = analyze([row(typ="실험완성")])
        why = r["특허"]["people"]["A"]["rows"][0]["_why"]
        self.assertIn("예측 가능성", why)

    def test_bad_columns(self):
        tmp = Path(tempfile.mkdtemp()) / "x.csv"
        tmp.write_text("이름,역할\nA,착상\n", encoding="utf-8")
        _, errs = led.read_ledger(tmp)
        self.assertTrue(errs)

    def test_bad_values_exit_2(self):
        code, _, err, _ = run_ledger([row(typ="열심히함")])
        self.assertEqual(code, 2)
        self.assertIn("기여유형", err)

    def test_strict_exit_codes(self):
        code, _, _, _ = run_ledger([row(), row(eid="E2", who="ChatGPT", typ="AI출력")], "--strict")
        self.assertEqual(code, 1)
        code2, _, _, _ = run_ledger([row()], "--strict")
        self.assertEqual(code2, 0)

    def test_report_and_json_files(self):
        tmp = tempfile.mkdtemp()
        rep, js = Path(tmp) / "r.md", Path(tmp) / "r.json"
        code, out, _, _ = run_ledger([row(), row(right="디자인", eid="D1", who="E", typ="디자인착상")], "--report", str(rep), "--json", str(js))
        self.assertEqual(code, 0)
        self.assertIn("잠정", rep.read_text(encoding="utf-8"))
        data = json.loads(js.read_text(encoding="utf-8"))
        self.assertEqual(data["디자인"]["candidates"], ["E"])


SAMPLE = """# 블렌더 세척 구조

## 해결하려는 과제
- 칼날 주변에 섬유질이 낀다

## 해결 수단
- 거름망 바깥 나선형 브러시 배치
- 세척 시간을 줄이고 편하게 쓴다
- 회전수 3단계 제어 알고리즘
  (부하 전류로 전환)

## 디자인 요소
- 육각 단면 실루엣

## 참여자
- 가람 | 사내 기구설계 | 신고자
- 다온 | 외부 모터 공급사 | 엔지니어
- ChatGPT | 도구 | 검토
- 라온 | 사내 | 팀장
"""


class InterviewTests(unittest.TestCase):
    def test_parse_sections(self):
        d = di.parse(SAMPLE)
        self.assertEqual(d["title"], "블렌더 세척 구조")
        self.assertEqual(len(d["solution"]), 3)
        self.assertIn("부하 전류", d["solution"][2])
        self.assertEqual(d["design"], ["육각 단면 실루엣"])
        self.assertEqual(len(d["people"]), 4)

    def test_goal_only_detection(self):
        self.assertTrue(di.goal_only("세척 시간을 줄이고 편하게 쓴다"))
        self.assertFalse(di.goal_only("소음을 줄이도록 하우징에 리브를 형성"))

    def test_warnings(self):
        d = di.parse(SAMPLE)
        w = " ".join(di.warnings(d, SAMPLE + "\n기여율 30%"))
        self.assertIn("E2", w)
        self.assertIn("기여율", w)
        self.assertIn("다온", w)
        self.assertIn("ChatGPT", w)
        self.assertNotIn("'ChatGPT' — 발명 귀속", w)

    def test_sheet_and_ledger(self):
        tmp = Path(tempfile.mkdtemp())
        src = tmp / "d.md"
        src.write_text(SAMPLE, encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            di.main([str(src), "--sheet", str(tmp / "s.md"), "--ledger", str(tmp / "l.csv")])
        sheet = (tmp / "s.md").read_text(encoding="utf-8")
        self.assertIn("### E1", sheet)
        self.assertIn("### D1", sheet)
        self.assertIn("목표만 말한 사람과 구분", sheet)
        self.assertIn("팀장", sheet)
        rows, errs = led.read_ledger(tmp / "l.csv")
        self.assertFalse(errs)
        self.assertEqual([r["요소ID"] for r in rows], ["E1", "E2", "E3", "D1"])
        self.assertIn("목표 문장", rows[1]["메모"])
        res = led.analyze(rows)  # 빈 장부: 핵심 요소마다 '착상자 없음'
        self.assertEqual(sum(f.startswith("[확인]") for f in res["특허"]["flags"]), 3)
        self.assertIn("판단 보류", res["특허"]["verdict"])

    def test_empty_disclosure_warns(self):
        d = di.parse("# 이름만\n")
        w = di.warnings(d, "# 이름만\n")
        self.assertTrue(any("해결 수단" in x for x in w))
        self.assertTrue(any("참여자" in x for x in w))


class UploadTests(unittest.TestCase):
    def test_skill_lint_passes(self):
        skill = HERE.parent / ".agents" / "skills" / "inventorship-interview" / "SKILL.md"
        self.assertEqual(build_upload.lint_skill(skill), [])

    def test_build_bundles(self):
        tmp = Path(tempfile.mkdtemp())
        made = build_upload.build(HERE.parent, tmp)
        self.assertEqual(len(made), 3)
        with zipfile.ZipFile(tmp / "inventorship-interview.zip") as z:
            names = z.namelist()
            self.assertIn("inventorship-interview/SKILL.md", names)
            self.assertIn("inventorship-interview/references/disclosure-template.md", names)
        with zipfile.ZipFile(tmp / "inventorship-interview-flat.zip") as z:
            self.assertIn("SKILL.md", z.namelist())


if __name__ == "__main__":
    unittest.main(verbosity=2)
