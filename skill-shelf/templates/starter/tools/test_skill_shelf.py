#!/usr/bin/env python3
"""test_skill_shelf.py — skill_shelf 시험 (표준 라이브러리만). 실행: python tools/test_skill_shelf.py"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import skill_shelf as ss  # noqa: E402


def mk(path, name, desc, body="## 지침\n단계별로 진행한다.\n", folder=None):
    d = os.path.join(path, folder or name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("---\nname: " + name + "\ndescription: " + desc + "\n---\n\n" + body)
    return d


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="shelf-")
        self.home = os.path.join(self.root, "home")
        self.proj = os.path.join(self.root, "proj")
        os.makedirs(self.proj)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def H(self, *p):
        return os.path.join(self.home, *p)

    def messy(self):
        mk(self.H(".claude", "skills"), "claim-chart", "청구항 구성요소와 선행문헌을 대응표로 만들 때 사용", body="v1\n")
        mk(self.H(".agents", "skills"), "claim-chart", "청구항 구성요소와 선행문헌을 대응표로 만들 때 사용", body="v2 다름\n")
        mk(self.H(".claude", "skills"), "report-writer", "회사 보고서 초안을 정해진 양식으로 작성할 때 사용")
        mk(self.H(".agents", "skills"), "report-writer", "회사 보고서 초안을 정해진 양식으로 작성할 때 사용")
        mk(self.H(".codex", "skills"), "memo-writer", "회사 보고서 초안을 정해진 양식으로 정리할 때 사용")
        inner = os.path.join(self.H(".claude", "skills"), "double")
        mk(inner, "double", "이중 폴더 시험용 스킬을 쓸 때 사용")
        mk(self.H(".claude", "skills", "synced"), "brand-voice", "브랜드 문체로 글을 다듬을 때 사용")
        os.makedirs(self.H(".claude", "skills", "not-a-skill"))
        mk(self.H(".claude", "skills"), "nodesc", "")
        mk(os.path.join(self.proj, ".claude", "skills"), "claim-chart", "프로젝트용 클레임 차트", body="v3 프로젝트\n")


class TestScanAnalyze(Base):
    def findings(self):
        sk, pr = ss.scan(self.proj, self.home)
        return sk, ss.analyze(sk, pr)

    def test_locations_and_synced(self):
        self.messy()
        sk, _f = self.findings()
        where = {(s["name"], s["where"]) for s in sk}
        self.assertIn(("brand-voice", "claude.ai 동기화(읽기 전용)"), where)
        self.assertNotIn("synced", {s["name"] for s in sk})

    def test_conflict_and_shadowing(self):
        self.messy()
        _s, f = self.findings()
        conf = [x for x in f if x["level"] == "FAIL" and x["path"] == "claim-chart"]
        self.assertEqual(len(conf), 1)
        self.assertIn("전역(개인)이 프로젝트보다 우선", conf[0]["msg"])
        self.assertIn("isolate claim-chart", conf[0]["fix"])

    def test_identical_copies_info(self):
        self.messy()
        _s, f = self.findings()
        same = [x for x in f if x["path"] == "report-writer"]
        self.assertEqual(same[0]["level"], "INFO")
        self.assertIn("같은 내용 2벌", same[0]["msg"])

    def test_similar_descriptions(self):
        self.messy()
        _s, f = self.findings()
        self.assertTrue([x for x in f if x["level"] == "WARN" and "memo-writer" in x["path"] and "report-writer" in x["path"]])

    def test_structure_problems(self):
        self.messy()
        _s, f = self.findings()
        msgs = " ".join(x["msg"] for x in f)
        self.assertIn("한 겹 더 들어가", msgs)
        self.assertIn("SKILL.md가 없는 폴더: not-a-skill", msgs)
        self.assertIn("nodesc: description이 비어", msgs)

    def test_budgets_and_codex_cap(self):
        for i in range(60):
            mk(self.H(".agents", "skills"), f"skill-{i:02d}", "아주 긴 설명 " * 20 + f"번호 {i}")
        sk, pr = ss.scan(None, self.home)
        b = ss.budgets(sk)
        self.assertEqual(b["codex"]["skills"], 60)
        self.assertGreater(b["codex"]["list_chars"], ss.CODEX_LIST_CHARS)
        rep = ss.audit_report(sk, ss.analyze(sk, pr), b)
        self.assertIn("Codex 기본 예산", rep)
        self.assertEqual(b["claude"]["skills"], 0)

    def test_instruction_tokens(self):
        with open(os.path.join(self.proj, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("규칙 " * 400)
        b = ss.budgets([], self.proj)
        self.assertGreater(b["instructions_tokens"], 300)

    def test_est_tokens(self):
        self.assertEqual(ss.est_tokens("abcd" * 10), 10)
        self.assertGreater(ss.est_tokens("가나다"), ss.est_tokens("abc"))


class TestActions(Base):
    def test_fix_nesting(self):
        outer = os.path.join(self.H(".claude", "skills"), "double")
        mk(outer, "double", "이중 폴더 시험용 스킬을 쓸 때 사용")
        with open(os.path.join(outer, "stray.txt"), "w") as f:
            f.write("x")
        plan, msg = ss.fix_nesting(outer, apply=False, home=self.home)
        self.assertIn("미리보기", msg)
        self.assertFalse(os.path.isfile(os.path.join(outer, "SKILL.md")))
        plan, msg = ss.fix_nesting(outer, apply=True, home=self.home)
        self.assertTrue(os.path.isfile(os.path.join(outer, "SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(outer, "stray.txt")))
        self.assertTrue(os.path.isdir(self.H(".skill-archive")))
        self.assertIsNone(ss.fix_nesting(outer, home=self.home)[0])

    def test_isolate(self):
        g = mk(self.H(".claude", "skills"), "claim-chart", "청구항 대응표를 만들 때 사용")
        plan, msg = ss.isolate("claim-chart", self.proj, apply=False, home=self.home)
        self.assertIn("미리보기", msg)
        self.assertTrue(os.path.isdir(g))
        plan, msg = ss.isolate("claim-chart", self.proj, apply=True, home=self.home)
        self.assertTrue(msg.startswith("완료"))
        self.assertFalse(os.path.exists(g))
        for sub in (".agents", ".claude"):
            self.assertTrue(os.path.isfile(os.path.join(self.proj, sub, "skills", "claim-chart", "SKILL.md")))
        self.assertTrue(any("claim-chart" in r for r, _d, _f in os.walk(self.H(".skill-archive"))))
        self.assertIsNone(ss.isolate("none", self.proj, home=self.home)[0])

    def test_isolate_keep_global_and_conflict_stop(self):
        mk(self.H(".agents", "skills"), "s1", "시험 스킬을 쓸 때 사용")
        mk(os.path.join(self.proj, ".agents", "skills"), "s1", "이미 있음")
        plan, msg = ss.isolate("s1", self.proj, apply=True, home=self.home, keep_global=True)
        self.assertTrue(msg.startswith("중단"))
        self.assertTrue(os.path.isdir(self.H(".agents", "skills", "s1")))

    def test_migrate(self):
        src = mk(self.H(".claude", "skills"), "claim-chart", "청구항 대응표를 만들 때 사용")
        plan, msg = ss.migrate(src, "agents", apply=False, home=self.home)
        self.assertIn("미리보기", msg)
        plan, msg = ss.migrate(src, "agents", apply=True, home=self.home)
        self.assertTrue(os.path.isfile(self.H(".agents", "skills", "claim-chart", "SKILL.md")))
        self.assertTrue(msg.startswith("완료"))
        plan, _m = ss.migrate(src, "codex", home=self.home)
        self.assertTrue(any("~/.agents/skills" in p for p in plan))
        mk(self.H(".gemini", "config", "skills"), "claim-chart", "다른 내용")
        _p, msg = ss.migrate(src, "gemini", apply=True, home=self.home)
        self.assertTrue(msg.startswith("중단"))
        _p, msg = ss.migrate(src, "gemini", apply=True, home=self.home, force=True)
        self.assertTrue(msg.startswith("완료"))
        self.assertEqual(ss.tree_hash(self.H(".gemini", "config", "skills", "claim-chart")), ss.tree_hash(src))

    def test_migrate_nested_and_project(self):
        outer = os.path.join(self.root, "dl", "pkg")
        mk(outer, "pkg", "내려받은 스킬을 쓸 때 사용")
        plan, msg = ss.migrate(outer, "project", project=self.proj, apply=True, home=self.home)
        self.assertIn("자동으로 폈음", plan[0])
        self.assertTrue(os.path.isfile(os.path.join(self.proj, ".claude", "skills", "pkg", "SKILL.md")))
        with self.assertRaises(ValueError):
            ss.migrate(outer, "nowhere", home=self.home)

    def test_cli_audit_exit_codes(self):
        mk(self.H(".claude", "skills"), "ok-one", "평범한 스킬을 쓸 때 사용")
        old = os.environ.get("HOME"), os.environ.get("USERPROFILE")
        os.environ["HOME"] = os.environ["USERPROFILE"] = self.home
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = ss.main(["audit", "--project", self.proj, "--report", os.path.join(self.root, "r.md")])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isfile(os.path.join(self.root, "r.md")))
        finally:
            for k, v in zip(("HOME", "USERPROFILE"), old):
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


class TestStarter(unittest.TestCase):
    def test_starter_skill_shape(self):
        d = os.path.join(STARTER, ".agents", "skills", "skill-shelf")
        with open(os.path.join(d, "SKILL.md"), encoding="utf-8") as f:
            meta, body = ss.parse_frontmatter(f.read())
        self.assertEqual(meta["name"], "skill-shelf")
        self.assertLessEqual(len(meta["description"]), 200)
        self.assertGreater(len(body), 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
