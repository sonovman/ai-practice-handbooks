#!/usr/bin/env python3
"""test_tools.py — orca_preflight · skillkit · worktree_lab 시험 (표준 라이브러리 + git)
실행: python tools/test_tools.py
"""
import io
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import orca_preflight as op  # noqa: E402
import skillkit as sk  # noqa: E402
import worktree_lab as wl  # noqa: E402

HAS_GIT = shutil.which("git") is not None


def levels(res, part):
    return [c["level"] for c in res["checks"] if part in c["title"]]


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = fn(*a, **k)
    return r, buf.getvalue()


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="orcatest-")
        cfg = os.path.join(self.root, "g.cfg")
        with open(cfg, "w") as f:
            f.write("[user]\n\tname = T\n\temail = t@e.com\n[init]\n\tdefaultBranch = main\n")
        self.old = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}
        os.environ.update(GIT_CONFIG_GLOBAL=cfg, GIT_CONFIG_NOSYSTEM="1")

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(self.root, ignore_errors=True)

    def git(self, *a, cwd):
        subprocess.run(["git"] + list(a), cwd=cwd, check=True, capture_output=True)

    def w(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def repo(self, name="p", commit=True):
        p = os.path.join(self.root, name)
        os.makedirs(p, exist_ok=True)
        self.git("init", "-b", "main", cwd=p)
        if commit:
            self.w(os.path.join(p, "README.md"), "# x\n")
            self.git("add", ".", cwd=p)
            self.git("commit", "-m", "init", cwd=p)
        return p

    def skill(self, base, name, desc="테스트용 스킬을 쓸 때 사용", body="## 지침\n충분히 긴 본문 내용입니다. 단계별로 진행한다.\n"):
        d = os.path.join(base, name)
        self.w(os.path.join(d, "SKILL.md"), f"---\nname: {name}\ndescription: {desc}\n---\n\n{body}")
        return d


class TestYaml(unittest.TestCase):
    def test_block_list_with_comments(self):
        items, notes = op.parse_orca_yaml("worktree:\n  sharedDirectories:\n    - node_modules  # big\n    - .cache\nother: 1\n")
        self.assertEqual(items, ["node_modules", ".cache"])
        self.assertEqual(notes, [])

    def test_inline_and_other_keys(self):
        items, _n = op.parse_orca_yaml("# c\nworktree:\n  setup: x\n  sharedDirectories: [inbox, '.venv']\n")
        self.assertEqual(items, ["inbox", ".venv"])

    def test_no_worktree(self):
        self.assertEqual(op.parse_orca_yaml("sharedDirectories:\n  - x\n")[0], [])


@unittest.skipUnless(HAS_GIT, "git 필요")
class TestPreflight(Sandbox):
    def test_not_repo_and_no_commit(self):
        plain = os.path.join(self.root, "plain")
        os.makedirs(plain)
        self.assertIn(op.FAIL, levels(op.check(plain), "Git 저장소가 아닙니다"))
        p = self.repo("empty", commit=False)
        r = op.check(p)
        self.assertIn(op.FAIL, levels(r, "최초 커밋이 없습니다"))
        self.assertEqual(op.overall(r), 2)

    def test_shared_dirs_rules(self):
        p = self.repo()
        self.w(os.path.join(p, ".gitignore"), "inbox/\ncache/\n")
        os.makedirs(os.path.join(p, "inbox"))
        os.makedirs(os.path.join(p, "src"))
        self.w(os.path.join(p, "src", "a.py"), "x=1\n")
        os.makedirs(os.path.join(p, "notignored"))
        self.git("add", ".", cwd=p)
        self.git("commit", "-m", "c", cwd=p)
        self.w(os.path.join(p, "orca.yaml"), "worktree:\n  sharedDirectories:\n    - inbox\n    - missing\n    - src\n    - notignored\n    - node_*\n")
        r = op.check(p)
        self.assertIn(op.OK, levels(r, "공유 폴더 'inbox'"))
        self.assertIn(op.WARN, levels(r, "'missing'"))
        self.assertIn(op.WARN, levels(r, "'src' — Git이 추적"))
        self.assertIn(op.WARN, levels(r, "'notignored' — .gitignore"))
        self.assertIn(op.WARN, levels(r, "패턴은 쓸 수 없습니다"))

    def test_worktreeinclude_rules(self):
        p = self.repo()
        self.w(os.path.join(p, ".gitignore"), ".env\nlocal.json\n")
        self.w(os.path.join(p, ".env"), "K=1\n")
        self.w(os.path.join(p, "plain.txt"), "x\n")
        self.w(os.path.join(p, ".worktreeinclude"), "# c\n\n.env\n*.local\n!.env\nlocal.json\nplain.txt\nREADME.md\n")
        r = op.check(p)
        self.assertIn(op.OK, levels(r, "복사 항목 '.env'"))
        self.assertEqual(len(levels(r, "glob·부정")), 2)
        self.assertIn(op.WARN, levels(r, "'local.json' — 원본에 없습니다"))
        self.assertIn(op.WARN, levels(r, "'plain.txt' — .gitignore"))
        self.assertIn(op.INFO, levels(r, "'README.md' — 이미 커밋된"))

    def test_instructions_and_skills(self):
        p = self.repo()
        self.w(os.path.join(p, "AGENTS.md"), "# rules\n")
        self.assertIn(op.WARN, levels(op.check(p), "CLAUDE.md가 없습니다"))
        self.w(os.path.join(p, "CLAUDE.md"), "@AGENTS.md\n")
        self.assertIn(op.OK, levels(op.check(p), "@AGENTS.md를 가져옵니다"))
        self.skill(os.path.join(p, ".agents", "skills"), "alpha")
        os.makedirs(os.path.join(p, ".agents", "skills", "broken"))
        r = op.check(p)
        self.assertIn(op.FAIL, levels(r, "'broken'에 SKILL.md"))
        self.assertIn(op.WARN, levels(r, "Claude Code용 스킬 사본"))

    def test_confidential_not_ignored(self):
        p = self.repo()
        os.makedirs(os.path.join(p, "confidential"))
        self.assertIn(op.WARN, levels(op.check(p), "confidential 가 .gitignore"))

    def test_starter_kit_passes(self):
        p = os.path.join(self.root, "starter")
        shutil.copytree(STARTER, p, ignore=shutil.ignore_patterns("__pycache__"))
        self.w(os.path.join(p, ".env"), "KIPRIS_API_KEY=FAKE\n")
        self.git("init", "-b", "main", cwd=p)
        self.git("add", ".", cwd=p)
        self.git("commit", "-m", "initial commit", cwd=p)
        tracked = subprocess.run(["git", "ls-files"], cwd=p, capture_output=True, text=True).stdout
        self.assertNotIn("inbox/", tracked)
        self.assertNotIn(".env\n", tracked)
        quiet(sk.main, ["sync", "--project", p])
        r = op.check(p)
        self.assertNotIn(op.FAIL, [c["level"] for c in r["checks"]])
        self.assertIn(op.OK, levels(r, "공유 폴더 'inbox'"))
        self.assertIn(op.OK, levels(r, "복사 항목 '.env'"))
        self.assertIn(op.OK, levels(r, "프로젝트 스킬"))


class TestSkillkit(Sandbox):
    def test_lint_good_and_bad(self):
        base = os.path.join(self.root, "s")
        self.assertEqual(sk.lint(self.skill(base, "good-one")), [])
        bad = self.skill(base, "Bad_Name", desc="x" * 300 + " <b>")
        msgs = " ".join(m for _l, m in sk.lint(bad))
        self.assertIn("영문 소문자", msgs)
        self.assertIn("< >", msgs)
        os.makedirs(os.path.join(base, "nofile"))
        self.assertEqual(sk.lint(os.path.join(base, "nofile"))[0][0], "FAIL")
        miss = self.skill(base, "miss-ref", body="자세한 내용은 [가이드](references/guide.md)를 본다. 충분히 긴 본문.\n")
        self.assertIn("references/guide.md", " ".join(m for _l, m in sk.lint(miss)))

    def test_starter_skill_is_clean(self):
        d = os.path.join(STARTER, ".agents", "skills", "patent-orchestra")
        self.assertEqual([p for p in sk.lint(d) if p[0] == "FAIL"], [])
        self.assertEqual(sk.lint(d), [])

    def test_new_from_web_instructions(self):
        src = os.path.join(self.root, "web.md")
        self.w(src, "# 청구항 검토 비서\n너는 특허 청구항을 구성요소로 나누고 <명확성> 문제를 찾는 검토자다.\n1. 구성요소 표\n2. 문제점\n")
        kn = os.path.join(self.root, "guide.txt")
        self.w(kn, "사내 가이드\n")
        dest = os.path.join(self.root, "proj", ".agents", "skills")
        t = sk.new_skill("Claim Review", open(src, encoding="utf-8").read(), dest, knowledge=[kn])
        self.assertTrue(t.endswith("claim-review"))
        self.assertEqual([p for p in sk.lint(t) if p[0] == "FAIL"], [])
        text = open(os.path.join(t, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("references/guide.txt", text)
        self.assertTrue(os.path.isfile(os.path.join(t, "references", "guide.txt")))
        with self.assertRaises(FileExistsError):
            sk.new_skill("claim-review", "x", dest)
        with self.assertRaises(ValueError):
            sk.new_skill("한글만", "x", dest)

    def test_sync_cycle(self):
        p = os.path.join(self.root, "proj")
        a = self.skill(os.path.join(p, ".agents", "skills"), "one")
        self.skill(os.path.join(p, ".agents", "skills"), "two")
        self.skill(os.path.join(p, ".claude", "skills"), "claude-only")
        r = sk.sync(p, check_only=True)
        self.assertEqual(r["added"], ["one", "two"])
        self.assertFalse(os.path.exists(os.path.join(p, ".claude", "skills", "one")))
        sk.sync(p)
        self.assertEqual(sk.sync(p)["same"], ["one", "two"])
        self.w(os.path.join(a, "SKILL.md"), open(os.path.join(a, "SKILL.md"), encoding="utf-8").read() + "\n추가 줄\n")
        r = sk.sync(p, check_only=True)
        self.assertEqual(r["updated"], ["one"])
        self.assertEqual(r["orphan"], ["claude-only"])
        code, _o = quiet(sk.main, ["sync", "--project", p, "--check"])
        self.assertEqual(code, 1)
        quiet(sk.main, ["sync", "--project", p])
        self.assertEqual(quiet(sk.main, ["sync", "--project", p, "--check"])[0], 0)

    def test_import_list_and_duplicates(self):
        home = os.path.join(self.root, "home")
        g = self.skill(os.path.join(home, ".claude", "skills"), "claim-chart")
        self.skill(os.path.join(home, ".codex", "skills"), "claim-chart")
        p = os.path.join(self.root, "proj")
        os.makedirs(p)
        d = sk.import_skill(g, p)
        self.assertTrue(os.path.isfile(os.path.join(d, "SKILL.md")))
        rows = sk.list_skills(p, home=home)
        where = [r["where"] for r in rows if r["name"] == "claim-chart"]
        self.assertEqual(len(where), 3)
        with self.assertRaises(FileExistsError):
            sk.import_skill(g, p)

    def test_list_marks_mirror_not_duplicate(self):
        p = os.path.join(self.root, "proj")
        self.skill(os.path.join(p, ".agents", "skills"), "mirror-me")
        sk.sync(p)
        code, out = quiet(sk.main, ["list", "--project", p])
        self.assertIn("Claude Code용 사본", out)
        self.assertNotIn("⚠중복", out)

    def test_bundle_layouts(self):
        d = self.skill(os.path.join(self.root, "s"), "pack-me")
        self.w(os.path.join(d, "references", "a.md"), "a\n")
        z1, z2 = sk.bundle(d, os.path.join(self.root, "out"))
        n1 = zipfile.ZipFile(z1).namelist()
        n2 = zipfile.ZipFile(z2).namelist()
        self.assertIn("pack-me/SKILL.md", n1)
        self.assertIn("SKILL.md", n2)
        self.assertIn("references/a.md", n2)


@unittest.skipUnless(HAS_GIT, "git 필요")
class TestLab(unittest.TestCase):
    def test_lab(self):
        root = tempfile.mkdtemp(prefix="wtl-")
        try:
            log = "\n".join(wl.run(root))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        for s in ["[design-1]", "[design-2]", "landing/.git", "50대 감성", "20대 감성",
                  ".env 있음? True", ".env 있음? False", "Fast-forward"]:
            self.assertIn(s, log)
        self.assertNotIn(root, log)


if __name__ == "__main__":
    unittest.main(verbosity=2)
