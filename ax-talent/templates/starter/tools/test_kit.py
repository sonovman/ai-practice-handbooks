#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_kit.py — 키트 도구 시험 (표준 라이브러리만). 실행: python tools/test_kit.py"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
EX = os.path.join(STARTER, "examples")
sys.path.insert(0, HERE)

import assessment_lint  # noqa: E402
import build_upload  # noqa: E402
import calibration  # noqa: E402
import common  # noqa: E402
import panel_score  # noqa: E402
import routine_log  # noqa: E402
import score_audit  # noqa: E402


def run(mod, args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = mod.main(args)
    return code, buf.getvalue()


def tmpfile(text, suffix=".csv", enc="utf-8-sig"):
    fd, p = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "w", encoding=enc, newline="") as f:
        f.write(text)
    return p


class Common(unittest.TestCase):
    def test_prob(self):
        self.assertEqual(common.to_prob("70"), 0.7)
        self.assertEqual(common.to_prob("70%"), 0.7)
        self.assertEqual(common.to_prob("0.7"), 0.7)
        self.assertIsNone(common.to_prob(""))
        self.assertIsNone(common.to_prob("150"))

    def test_outcome(self):
        self.assertEqual(common.to_outcome("맞음"), 1)
        self.assertEqual(common.to_outcome("X"), 0)
        self.assertIsNone(common.to_outcome("-"))

    def test_cp949_csv(self):
        p = tmpfile("확신,결과\n70,맞음\n", enc="cp949")
        self.assertEqual(common.read_csv(p)[0]["확신"], "70")


class Audit(unittest.TestCase):
    def setUp(self):
        self.key = common.read_json(os.path.join(EX, "audit-task", "key.json"))

    def test_candidate_a(self):
        rows = common.read_csv(os.path.join(EX, "candidates", "지원자A-답안.csv"))
        r = score_audit.score(self.key, rows)
        self.assertEqual(r["missed"], ["D5", "D7"])
        self.assertEqual(len(r["false_positive_rows"]), 1)
        self.assertEqual(r["competencies"]["A1"]["suggested_level"], 5)
        self.assertEqual(r["competencies"]["C2"]["suggested_level"], 1)

    def test_candidate_b_guess_and_fp(self):
        rows = common.read_csv(os.path.join(EX, "candidates", "지원자B-답안.csv"))
        r = score_audit.score(self.key, rows)
        self.assertIn((2, "D6"), r["guessed"])
        self.assertEqual(len(r["false_positive_rows"]), 3)
        self.assertEqual(r["competencies"]["A2"]["suggested_level"], 1)

    def test_exit_codes(self):
        code, _ = run(score_audit, [os.path.join(EX, "audit-task", "key.json"), os.path.join(EX, "candidates", "지원자A-답안.csv")])
        self.assertEqual(code, 0)
        code, out = run(score_audit, [os.path.join(EX, "audit-task", "key.json"), os.path.join(EX, "candidates", "지원자B-답안.csv")])
        self.assertEqual(code, 1)
        self.assertIn("평가자 확인", out)

    def test_key_ids_unique_and_complete(self):
        ids = [d["id"] for d in self.key["defects"] + self.key["non_defects"]]
        self.assertEqual(len(ids), len(set(ids)))
        for d in self.key["defects"]:
            for f in ("competency", "severity", "desc", "keywords"):
                self.assertIn(f, d)

    def test_level_rule(self):
        self.assertEqual(score_audit.suggest_level(0.9, 0), 5)
        self.assertEqual(score_audit.suggest_level(0.9, 3), 4)
        self.assertEqual(score_audit.suggest_level(0.1, 5), 1)


class Panel(unittest.TestCase):
    def test_sample(self):
        rows = common.read_csv(os.path.join(EX, "ratings", "ratings.csv"))
        data, issues = panel_score.aggregate(rows)
        s = panel_score.summarize(data, panel_score.load_weights(os.path.join(EX, "assessment-plan.json")))
        self.assertAlmostEqual(s["지원자A"]["profile"]["A1"], 4.25, places=2)
        self.assertTrue(any("근거 없는 점수" in f for f in s["지원자B"]["flags"]))
        self.assertGreater(s["지원자A"]["weighted"], s["지원자B"]["weighted"])

    def test_gap_and_single_method(self):
        p = tmpfile("지원자,평가자,항목,점수,근거,방법\nX,R1,A1,5,ok,A\nX,R2,A1,2,ok,A\n")
        data, _ = panel_score.aggregate(common.read_csv(p))
        flags = panel_score.summarize(data, {})["X"]["flags"]
        self.assertTrue(any("토의" in f for f in flags))
        self.assertTrue(any("방법 1개" in f for f in flags))

    def test_no_label(self):
        _, out = run(panel_score, [os.path.join(EX, "ratings", "ratings.csv")])
        self.assertNotIn("위험군", out)
        self.assertNotIn("오케스트레이터", out)


class Lint(unittest.TestCase):
    def test_good_plan(self):
        e, w = assessment_lint.lint(common.read_json(os.path.join(EX, "assessment-plan.json")))
        self.assertEqual((e, w), ([], []))

    def test_draft_plan(self):
        e, w = assessment_lint.lint(common.read_json(os.path.join(EX, "draft-mistakes-plan.json")))
        joined = " ".join(e)
        for s in ("human_decision", "auto_grade", "구독", "평가자가 2명 미만", "ai_use", "notice.ai_rules"):
            self.assertIn(s, joined)
        self.assertTrue(any("D1" in x for x in w))

    def test_exit_code(self):
        code, _ = run(assessment_lint, [os.path.join(EX, "draft-mistakes-plan.json")])
        self.assertEqual(code, 2)


class Calib(unittest.TestCase):
    def test_overconfident(self):
        pairs = [(0.9, 1), (0.9, 0), (0.9, 0), (0.9, 1)] * 3
        r = calibration.analyze(pairs)
        self.assertAlmostEqual(r["gap"], 0.4, places=6)
        self.assertIn("과신", calibration.verdict(r))

    def test_perfect(self):
        r = calibration.analyze([(1.0, 1)] * 10)
        self.assertEqual(r["brier"], 0.0)

    def test_small_sample_exit(self):
        p = tmpfile("확신,결과\n70,맞음\n80,틀림\n")
        code, _ = run(calibration, [p])
        self.assertEqual(code, 1)


class Routine(unittest.TestCase):
    def test_sample(self):
        weeks, skipped = routine_log.summarize(common.read_csv(os.path.join(EX, "routine", "sample-4weeks.csv")))
        self.assertEqual(len(weeks), 4)
        self.assertEqual(skipped, 0)
        self.assertEqual(weeks[0]["ai"]["정답"], 3)
        self.assertTrue(any("AI 없이" in a for a in weeks[0]["advice"]))
        self.assertEqual(weeks[3]["first_answer"], 1.0)

    def test_form_template_reads(self):
        rows = common.read_csv(os.path.join(STARTER, "forms", "04-주간-루틴.csv"))
        self.assertIn("먼저내답", rows[0])


class Package(unittest.TestCase):
    def test_skills_frontmatter(self):
        for name in build_upload.SKILLS:
            t = open(os.path.join(STARTER, ".agents", "skills", name, "SKILL.md"), encoding="utf-8").read()
            m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", t)
            self.assertIsNotNone(m, name)
            self.assertEqual(m.group(1), name)
            self.assertLessEqual(len(m.group(2)), 200, name)

    def test_build_upload(self):
        tmp = tempfile.mkdtemp()
        old = build_upload.UPLOAD
        try:
            build_upload.UPLOAD = tmp
            with contextlib.redirect_stdout(io.StringIO()):
                build_upload.main()
            for name in build_upload.SKILLS:
                with zipfile.ZipFile(os.path.join(tmp, name + ".zip")) as z:
                    self.assertIn(name + "/SKILL.md", z.namelist())
                with zipfile.ZipFile(os.path.join(tmp, name + "-flat.zip")) as z:
                    self.assertIn("SKILL.md", z.namelist())
                    self.assertIn("scripts/common.py", z.namelist())
        finally:
            build_upload.UPLOAD = old
            shutil.rmtree(tmp)


if __name__ == "__main__":
    common.setup_stdout()
    unittest.main(verbosity=1)
