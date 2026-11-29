#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""agentkit.py 시험 — 표준 라이브러리 unittest.  실행: python tools/test_agentkit.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agentkit as ak  # noqa: E402


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = ak.main(list(argv))
    return code, buf.getvalue()


GOOD = """---
name: memo-summary
description: 회의록·통화 메모를 정해진 양식으로 요약할 때 사용한다.
---
# 회의록 요약

1. 입력을 읽는다.
2. templates/summary.md 양식으로 쓴다.
3. 체크포인트를 채운다.
"""

PRIOR = """[0041] 종래의 냉각 장치는 단일 유로를 사용한다.
[0042] 본 발명의 냉각 유로는 두 갈래로 나뉘어 압력 강하를 줄인다.
제어부는 온도 센서의 값을 읽는다.
[0043] 도 3은 출력부를 보여 준다.
"""


class LintTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def mk(self, name, text, files=()):
        p = os.path.join(self.d, name)
        write(os.path.join(p, "SKILL.md"), text)
        for f in files:
            write(os.path.join(p, f), "x")
        return p

    def test_good_skill_passes(self):
        p = self.mk("memo-summary", GOOD, ["templates/summary.md"])
        self.assertEqual(ak.lint_skill(p).code, ak.OK)

    def test_missing_reference_fails(self):
        p = self.mk("memo-summary", GOOD)
        r = ak.lint_skill(p)
        self.assertEqual(r.code, ak.FAIL)
        self.assertIn("templates/summary.md", r.text("t"))

    def test_name_dir_mismatch_fails(self):
        p = self.mk("other-name", GOOD, ["templates/summary.md"])
        self.assertEqual(ak.lint_skill(p).code, ak.FAIL)

    def test_bad_name_chars(self):
        p = self.mk("Memo_Summary", GOOD.replace("memo-summary", "Memo_Summary"), ["templates/summary.md"])
        self.assertIn("영문 소문자", ak.lint_skill(p).text("t"))

    def test_triggers_field_warns(self):
        t = GOOD.replace("---\n# ", "triggers:\n  - 회의록\n---\n# ")
        p = self.mk("memo-summary", t, ["templates/summary.md"])
        r = ak.lint_skill(p)
        self.assertEqual(r.code, ak.WARN)
        self.assertIn("description 문장 안에", r.text("t"))

    def test_long_description_warn_and_fail(self):
        t = GOOD.replace("회의록·통화 메모를 정해진 양식으로 요약할 때 사용한다.", "가" * 250 + " 때 사용")
        p = self.mk("memo-summary", t, ["templates/summary.md"])
        self.assertEqual(ak.lint_skill(p).code, ak.WARN)
        t2 = GOOD.replace("회의록·통화 메모를 정해진 양식으로 요약할 때 사용한다.", "가" * 1100)
        p2 = self.mk("memo-summary2", t2.replace("memo-summary", "memo-summary2"), ["templates/summary.md"])
        self.assertEqual(ak.lint_skill(p2).code, ak.FAIL)

    def test_no_situation_hint_warns(self):
        t = GOOD.replace("회의록·통화 메모를 정해진 양식으로 요약할 때 사용한다.", "회의록 요약 전문 스킬입니다")
        p = self.mk("memo-summary", t, ["templates/summary.md"])
        self.assertIn("언제 쓰는지", ak.lint_skill(p).text("t"))

    def test_double_nesting(self):
        p = os.path.join(self.d, "memo-summary")
        write(os.path.join(p, "memo-summary", "SKILL.md"), GOOD)
        r = ak.lint_skill(p)
        self.assertEqual(r.code, ak.FAIL)
        self.assertIn("한 겹 더", r.text("t"))

    def test_no_frontmatter(self):
        p = self.mk("memo-summary", "# 제목\n1. 단계\n")
        self.assertEqual(ak.lint_skill(p).code, ak.FAIL)

    def test_cache_files_fail_on_upload(self):
        p = self.mk("memo-summary", GOOD, ["templates/summary.md", ".DS_Store"])
        self.assertEqual(ak.lint_skill(p).code, ak.WARN)
        self.assertEqual(ak.lint_skill(p, upload=True).code, ak.FAIL)

    def test_folded_description(self):
        t = GOOD.replace("description: 회의록·통화 메모를 정해진 양식으로 요약할 때 사용한다.",
                         "description: >\n  회의록·통화 메모를\n  요약할 때 사용한다.")
        p = self.mk("memo-summary", t, ["templates/summary.md"])
        self.assertEqual(ak.lint_skill(p).code, ak.OK)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        write(os.path.join(self.d, "prior", "D1.txt"), PRIOR)

    def tearDown(self):
        shutil.rmtree(self.d)

    def cp(self, body):
        p = os.path.join(self.d, "cp.md")
        write(p, body)
        return run("checkpoint", p, "--root", self.d)

    def test_correct_paragraph(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 단락: 0042\n- 인용: \"냉각 유로는 두 갈래로 나뉘어\"\n")
        self.assertEqual(code, ak.OK, out)

    def test_fabricated_paragraph(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 단락: 0077\n- 인용: 냉각 유로는 두 갈래로 나뉘어\n")
        self.assertEqual(code, ak.FAIL)
        self.assertIn("지어낸", out)
        self.assertNotIn("위치(단락·줄)를 적지 않음", out)

    def test_wrong_paragraph_hint(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 단락: 0041\n- 인용: 냉각 유로는 두 갈래로 나뉘어\n")
        self.assertEqual(code, ak.FAIL)
        self.assertIn("[0042]", out)

    def test_blank_left(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 단락: ____\n- 인용: 빈칸\n")
        self.assertEqual(code, ak.FAIL)
        self.assertIn("빈칸 그대로", out)

    def test_line_number(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 줄: 3\n- 인용: 제어부는 온도 센서의 값을 읽는다\n")
        self.assertEqual(code, ak.OK, out)
        code, _ = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 줄: 1\n- 인용: 제어부는 온도 센서의 값을 읽는다\n")
        self.assertEqual(code, ak.FAIL)

    def test_missing_file(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D9.txt\n- 단락: 0042\n- 인용: 냉각 유로는 두 갈래로\n")
        self.assertEqual(code, ak.FAIL)

    def test_no_location_warns(self):
        code, out = self.cp("## CP-1\n- 파일: prior/D1.txt\n- 인용: 도 3은 출력부를 보여 준다\n")
        self.assertEqual(code, ak.WARN)


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.src = os.path.join(self.d, "my-skills")
        write(os.path.join(self.src, "memo-summary", "SKILL.md"), GOOD)
        self.t1 = os.path.join(self.d, "proj", ".claude", "skills")
        self.t2 = os.path.join(self.d, "proj", ".agents", "skills")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_preview_changes_nothing(self):
        code, _ = run("sync", "--source", self.src, "--target", self.t1)
        self.assertEqual(code, ak.WARN)
        self.assertFalse(os.path.exists(os.path.join(self.t1, "memo-summary")))

    def test_copy_then_ok(self):
        run("sync", "--source", self.src, "--target", self.t1, "--target", self.t2, "--apply")
        self.assertTrue(os.path.isfile(os.path.join(self.t2, "memo-summary", "SKILL.md")))
        code, _ = run("sync", "--source", self.src, "--target", self.t1, "--target", self.t2)
        self.assertEqual(code, ak.OK)

    def test_drift_detected_and_force_backup(self):
        run("sync", "--source", self.src, "--target", self.t1, "--apply")
        write(os.path.join(self.src, "memo-summary", "SKILL.md"), GOOD + "\n4. 추가 단계\n")
        code, out = run("sync", "--source", self.src, "--target", self.t1, "--apply")
        self.assertEqual(code, ak.FAIL)
        code, out = run("sync", "--source", self.src, "--target", self.t1, "--apply", "--force")
        self.assertEqual(code, ak.OK, out)
        self.assertTrue(os.path.isdir(os.path.join(self.t1, ".skill-sync-backup")))

    @unittest.skipIf(os.name == "nt", "Windows 심볼릭 링크는 권한에 따라 다름")
    def test_link_mode(self):
        run("sync", "--source", self.src, "--target", self.t1, "--mode", "link", "--apply")
        self.assertTrue(os.path.islink(os.path.join(self.t1, "memo-summary")))
        code, out = run("sync", "--source", self.src, "--target", self.t1, "--mode", "link")
        self.assertEqual(code, ak.OK)
        self.assertIn("링크 연결됨", out)


class LedgerHealthTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.twin = os.path.join(self.d, "twin")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_promote_needs_human_approval(self):
        for i in range(3):
            run("ledger", "add", "--twin", self.twin, "--tag", "현저한효과", "--feedback", f"피드백 {i}")
        run("ledger", "add", "--twin", self.twin, "--tag", "단순변경", "--feedback", "하나뿐")
        code, out = run("ledger", "promote", "--twin", self.twin, "--min", "3")
        self.assertEqual(code, ak.WARN)
        self.assertIn("현저한효과", out)
        self.assertNotIn("## 단순변경", out)
        self.assertFalse(os.path.exists(os.path.join(self.twin, "principles.md")))
        run("ledger", "approve", "--twin", self.twin, "--tag", "현저한효과", "--principle", "원칙 문장")
        code, out = run("ledger", "promote", "--twin", self.twin, "--min", "3")
        self.assertEqual(code, ak.OK)
        with open(os.path.join(self.twin, "principles.md"), encoding="utf-8") as f:
            self.assertIn("J001, J002, J003", f.read())

    def test_health_flags(self):
        log = os.path.join(self.d, "run.jsonl")
        run("log", log, "--step", "03", "--tokens", "40000", "--seconds", "20")
        for _ in range(3):
            run("log", log, "--step", "05", "--tokens", "40000", "--seconds", "120",
                "--checkpoint", "CP-2", "--passed", "no")
        code, out = run("health", log, "--max-tokens", "150000")
        self.assertEqual(code, ak.FAIL)
        self.assertIn("한도", out)
        self.assertIn("연속 3회", out)

    def test_health_ok(self):
        log = os.path.join(self.d, "run.jsonl")
        with open(log, "w", encoding="utf-8") as f:
            f.write(json.dumps({"step": "01", "tokens": 1000, "seconds": 5}) + "\n")
        code, _ = run("health", log)
        self.assertEqual(code, ak.OK)


class KitSelfTest(unittest.TestCase):
    """키트에 들어 있는 스킬들이 스스로의 점검을 통과하는지."""

    def test_bundled_skills_pass(self):
        starter = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        paths = [
            os.path.join(starter, ".agents", "skills", "agent-harness"),
            os.path.join(starter, "examples", "skills", "patent-claim-chart-sample"),
        ]
        for p in paths:
            if os.path.isdir(p):
                r = ak.lint_skill(p)
                self.assertEqual(r.code, ak.OK, r.text(p))

    def test_skill_script_copy_is_current(self):
        here = os.path.dirname(os.path.abspath(__file__))
        copy = os.path.join(os.path.dirname(here), ".agents", "skills", "agent-harness", "scripts", "agentkit.py")
        if os.path.isfile(copy):
            with open(copy, "rb") as a, open(os.path.join(here, "agentkit.py"), "rb") as b:
                self.assertEqual(a.read(), b.read(), "스킬 안 scripts/agentkit.py가 tools/ 최신본과 다름")


if __name__ == "__main__":
    unittest.main(verbosity=2)
