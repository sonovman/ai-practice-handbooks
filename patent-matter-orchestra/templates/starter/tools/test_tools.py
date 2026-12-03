# -*- coding: utf-8 -*-
"""키트 시험 (unittest, 표준 라이브러리). 사용: python tools/test_tools.py
연습용 가상 사건을 임시 폴더에 복사해서 돌리므로 원래 폴더는 바뀌지 않는다."""
import csv, datetime as dt, io, json, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common, claim_split, question_gen, answers_check, brief_lint, logic_check, review_draft, matter_preflight, \
    matter_status, record_index, extract_text, build_knowledge, build_upload, orca_cmd_check  # noqa: E402

KIT = HERE.parent


def set_csv(path, key, updates):
    rows = common.read_csv(path)
    fields = list(rows[0].keys())
    for r in rows:
        if r[fields[0]] in updates:
            r[key] = updates[r[fields[0]]]
    common.write_csv(path, rows, fields)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()) / "kit"
        shutil.copytree(KIT, self.tmp, ignore=shutil.ignore_patterns("__pycache__", "upload", "desktop"))
        self.text = common.read_text(self.tmp / "record/text/특허공보.txt")

    def tearDown(self):
        shutil.rmtree(self.tmp.parent, ignore_errors=True)


class ClaimSplit(Base):
    def test_split_and_map(self):
        claim, els, subject, leg, issues = claim_split.analyse(self.text, "1")
        self.assertEqual([e["id"] for e in els], ["1A", "1B", "1C", "1D", "1E", "1F"])
        self.assertEqual(els[-1]["kind"], "특징부")
        self.assertEqual(subject, "무선 청소기의 흡입헤드")
        self.assertEqual(leg["31"], "베어링 홈")
        self.assertEqual(els[3]["primary"], "31")
        self.assertIn("[0024]", els[5]["paragraphs"])
        self.assertIn("도3", els[5]["figures"])
        self.assertFalse([i for i in issues if i[0] == "실패"])

    def test_wrong_numeral_and_antecedent(self):
        bad = self.text.replace("베어링 홈(31); 및", "베어링 홈(30); 및").replace("상기 회전 브러시(20)의 일단", "상기 회전 롤러(20)의 일단")
        _, _, _, _, issues = claim_split.analyse(bad, "1")
        msgs = " ".join(i[2] for i in issues)
        self.assertIn("베어링 홈(30)", msgs)
        self.assertIn("선행 기재 없음", msgs)

    def test_missing_claim(self):
        with self.assertRaises(SystemExit):
            claim_split.claim_text(self.text, "9")


class Questions(Base):
    def test_make_ids_follow_issues(self):
        rows = question_gen.make(common.read_csv(self.tmp / "case/issues.csv"))
        ids = [r["q_id"] for r in rows]
        self.assertIn("Q-02-1", ids)
        self.assertNotIn("Q-03-1", ids)  # I-03은 기술정보가 필요 없는 쟁점
        self.assertFalse([x for x in question_gen.lint(rows) if x[0] == "실패"])

    def test_lint_catches_legal_and_leading(self):
        rows = [{"q_id": "Q-1", "element": "1F", "evidence_wanted": "", "question": "X-100이 구성 1F를 침해하는 것 맞죠?"}]
        res = question_gen.lint(rows)
        kinds = " ".join(r[2] for r in res)
        self.assertIn("법적 판단", kinds)
        self.assertIn("답을 정해", kinds)
        self.assertIn("근거자료", kinds)


class Answers(Base):
    def test_status_and_flags(self):
        qs = question_gen.make(common.read_csv(self.tmp / "case/issues.csv"))
        res, status = answers_check.check(qs, common.read_csv(self.tmp / "case/answers.csv"))
        msgs = " ".join(f"{r[1]} {r[2]}" for r in res)
        self.assertIn("Q-02-2 확인 정도 '추정'", msgs)
        self.assertIn("근거자료", msgs)
        self.assertIn("답변 없음", msgs)
        self.assertEqual(dict(status["I-02"])["Q-02-1"], "확인")


class Brief(Base):
    def test_draft_errors(self):
        text = common.read_text(self.tmp / "record/text/대리인초안.txt")
        res = brief_lint.lint(text, self.tmp)
        msgs = " ".join(r[2] for r in res)
        self.assertIn("숫자 불일치", msgs)
        self.assertIn("같은 문장은 [7]면", msgs)
        self.assertIn("2019후0005", msgs)
        self.assertIn("청구인에게 특허", msgs)
        self.assertIn("측면 커버(31)", msgs)
        self.assertTrue(all(r[1].endswith("면") for r in res))

    def test_clean_text_passes(self):
        good = "확인대상발명의 측면 커버(30)는 「측면 커버를 약 30도 돌린 상태」(확인대상발명설명서, 2면)로 도시된다.\n"
        self.assertEqual(brief_lint.lint(good, self.tmp), [])


GOOD_BLOCK = """### I-02 회전 해제
- 결론: 확인대상발명도 구성 1F를 갖춘 것으로 볼 여지가 크다
- 주장: 버튼을 누르지 않고 커버만 돌려도 잠금이 풀린다
- 근거: 설명서 도4(b) 「측면 커버를 약 30도 돌린 상태」(확인대상발명설명서, 2면) · 시험 결과 Q-02-1
- 불리한 자료: 「슬라이드 버튼을 밀어야 열리며」(청구서, 4면)
- 예상 반박: 회전은 버튼 조작의 보조일 뿐이다
- 답: 버튼을 누르지 않은 상태의 시험 영상으로 반박한다
"""


class Logic(Base):
    def test_good_block(self):
        issues = common.read_csv(self.tmp / "case/issues.csv")
        res = logic_check.check(GOOD_BLOCK, issues, common.read_csv(self.tmp / "case/answers.csv"))
        self.assertFalse([r for r in res if r[0] == "실패"], res)

    def test_bad_block(self):
        bad = """### I-02 회전 해제
- 결론: 명백히 구성 1F를 갖춘다
- 주장: 확인대상발명은 구성 1F를 갖추고 있다
- 근거: 확인대상발명은 구성 1F를 갖추고 있으므로
- 예상 반박: 버튼 조작이 필요하다
### I-07 없는 쟁점
- 결론: 볼 여지가 있다
- 주장: 연결 구조가 같다
- 근거: Q-02-2
- 불리한 자료: 없음
- 예상 반박: -
- 답: -
"""
        set_csv(self.tmp / "case/issues.csv", "decision", {"I-01": "주장"})
        res = logic_check.check(bad, common.read_csv(self.tmp / "case/issues.csv"), common.read_csv(self.tmp / "case/answers.csv"))
        msgs = " ".join(r[2] for r in res)
        for want in ("단정", "순환", "원문 위치", "답이 없음", "쟁점표에 없는", "'추정' 답변", "문서에 없음", "불리한 자료 '없음'"):
            self.assertIn(want, msgs)


class Review(Base):
    def test_review_table_and_missing_issue(self):
        set_csv(self.tmp / "case/issues.csv", "decision", {"I-01": "주장", "I-02": "주장", "I-03": "주장"})
        text = common.read_text(self.tmp / "record/text/대리인초안.txt")
        rows = review_draft.review(text, common.read_csv(self.tmp / "case/issues.csv"), root=self.tmp)
        kinds = {r[2] for r in rows}
        self.assertTrue({"숫자", "인용", "판례", "당사자", "부호", "표현", "누락"} <= kinds, kinds)
        md = review_draft.to_md(rows, "x.txt")
        self.assertIn("| 번호 | 위치 |", md)
        self.assertIn("I-01", md)


class Preflight(Base):
    def test_preflight(self):
        build_upload.sync(self.tmp)
        rows = matter_preflight.check(self.tmp, dt.date(2026, 12, 3))
        d = {r[1]: r for r in rows}
        self.assertEqual(d["필수 파일"][0], "통과", d["필수 파일"])
        self.assertEqual(d["스킬 사본"][0], "통과")
        self.assertEqual(d["기한: 1차 질문지 회신(개발팀)"][0], "주의")
        (self.tmp / ".claude/skills/patent-matter-orchestra/SKILL.md").write_text("changed", encoding="utf-8")
        d = {r[1]: r for r in matter_preflight.check(self.tmp, dt.date(2026, 12, 20))}
        self.assertEqual(d["스킬 사본"][0], "실패")
        self.assertEqual(d["기한: 1차 질문지 회신(개발팀)"][0], "실패")

    def test_sync_folder_fails(self):
        p = self.tmp.parent / "OneDrive" / "case"
        shutil.copytree(self.tmp, p)
        rows = matter_preflight.check(p, dt.date(2026, 12, 3))
        self.assertEqual(rows[0][0], "실패")


class StatusIndexKnowledge(Base):
    def test_status_and_gate(self):
        rows, nxt = matter_status.status(self.tmp)
        self.assertEqual(nxt[0], "S1")
        (self.tmp / "work/T1").mkdir(parents=True)
        (self.tmp / "work/T1/elements.md").write_text("x", encoding="utf-8")
        (self.tmp / "work/T2").mkdir()
        (self.tmp / "work/T2/check.md").write_text("x", encoding="utf-8")
        g = self.tmp / "gates/G1.md"
        g.write_text(g.read_text(encoding="utf-8").replace("[ ] 진행", "[x] 진행"), encoding="utf-8")
        rows, nxt = matter_status.status(self.tmp)
        self.assertEqual(nxt[0], "S2·S3")

    def test_record_index(self):
        rows = record_index.index(self.tmp)
        ex = {r["exhibit"] for r in rows}
        self.assertIn("을2", ex)
        self.assertTrue((self.tmp / "record/INDEX.csv").exists())

    def test_extract_format(self):
        text, empty = extract_text.format_pages(["가", "", "다"])
        self.assertIn("=== 3면 ===\n다", text)
        self.assertEqual(empty, [2])
        self.assertEqual(common.pages(text)[3].strip(), "다")
        self.assertEqual(extract_text.target_name(Path("갑 제4호증의 1 판결.pdf")), "갑4-1")

    def test_knowledge(self):
        k = build_knowledge.build(self.tmp)
        self.assertEqual(len(k), 6)
        self.assertIn("MATTER-2027-001", k["K1_사건개요와_기한"])
        self.assertIn("I-02", k["K3_쟁점표"])
        self.assertNotIn("internal", " ".join(k.values()).lower().replace("internal/", ""))


class UploadAndOrca(Base):
    def test_upload_bundles(self):
        out = build_upload.build(self.tmp, self.tmp / "upload")
        import zipfile
        names = zipfile.ZipFile(out / "patent-matter-orchestra-flat.zip").namelist()
        self.assertIn("SKILL.md", names)
        self.assertIn("patent-matter-orchestra/SKILL.md", zipfile.ZipFile(out / "patent-matter-orchestra.zip").namelist())

    def test_skill_frontmatter(self):
        s = (self.tmp / ".agents/skills/patent-matter-orchestra/SKILL.md").read_text(encoding="utf-8")
        desc = [l for l in s.splitlines() if l.startswith("description:")][0][len("description:"):].strip()
        self.assertLessEqual(len(desc), 200)
        self.assertIn("name: patent-matter-orchestra", s)

    def test_orca_cmd_check(self):
        schema = {"orchestration worker-start": {"environment", "spec-file", "task-title", "worktree", "agent"},
                  "orchestration run-create": {"environment", "objective"}, "status": set()}
        n, bad = orca_cmd_check.check("`orca orchestration worker-start --spec-file a --agent claude`\n`orca orchestration worker-start --nope x`", schema)
        self.assertEqual(n, 2)
        self.assertEqual(len(bad), 1)


if __name__ == "__main__":
    common.utf8()
    unittest.main(verbosity=1)
