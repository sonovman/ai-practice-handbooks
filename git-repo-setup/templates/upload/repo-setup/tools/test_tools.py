#!/usr/bin/env python3
"""test_tools.py — repo_doctor · make_commands · practice_lab 시험 (표준 라이브러리 + git)

실행: python tools/test_tools.py
임시 폴더에 가짜 저장소를 만들어 시험하며, 전역 Git 설정은 건드리지 않습니다.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gitignore_check as gc  # noqa: E402
import make_commands as mc  # noqa: E402
import practice_lab  # noqa: E402
import repo_doctor as rd  # noqa: E402

HAS_GIT = shutil.which("git") is not None


def levels(result, title_part):
    return [c["level"] for c in result["checks"] if title_part in c["title"]]


class GitSandbox(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="doctor-")
        cfg = os.path.join(self.root, "t.gitconfig")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write("[user]\n\tname = Test\n\temail = t@example.com\n[init]\n\tdefaultBranch = main\n")
        self._env = {k: os.environ.get(k) for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")}
        os.environ["GIT_CONFIG_GLOBAL"] = cfg
        os.environ["GIT_CONFIG_NOSYSTEM"] = "1"

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.root, ignore_errors=True)

    def git(self, *args, cwd=None):
        subprocess.run(["git"] + list(args), cwd=cwd or self.root, check=True,
                       capture_output=True, text=True)

    def make_repo(self, name, commit=True):
        p = os.path.join(self.root, name)
        os.makedirs(p, exist_ok=True)
        self.git("init", "-b", "main", cwd=p)
        if commit:
            with open(os.path.join(p, "README.md"), "w") as f:
                f.write("# x\n")
            self.git("add", ".", cwd=p)
            self.git("commit", "-m", "init", cwd=p)
        return p


@unittest.skipUnless(HAS_GIT, "git 필요")
class TestDoctor(GitSandbox):
    def test_plain_folder(self):
        p = os.path.join(self.root, "plain")
        os.makedirs(p)
        r = rd.diagnose(p)
        self.assertFalse(r["info"]["is_repo"])
        self.assertTrue(levels(r, "일반 폴더"))

    def test_parent_folder_lists_children(self):
        self.make_repo(os.path.join("Projects", "a"))
        self.make_repo(os.path.join("Projects", "b"))
        r = rd.diagnose(os.path.join(self.root, "Projects"))
        hit = [c for c in r["checks"] if "하위에 저장소" in c["title"]]
        self.assertTrue(hit)
        self.assertIn("a", hit[0]["detail"])

    def test_duplicate_folder_from_outside_and_inside(self):
        inner = self.make_repo(os.path.join("web-handbook", "web-handbook"))
        outer = os.path.dirname(inner)
        self.assertIn(rd.WARN, levels(rd.diagnose(outer), "중복 폴더"))
        self.assertIn(rd.WARN, levels(rd.diagnose(inner), "중복 폴더"))

    def test_no_commit_warns(self):
        p = self.make_repo("empty", commit=False)
        self.assertIn(rd.WARN, levels(rd.diagnose(p), "커밋이 하나도"))

    def test_no_remote_info_and_no_upstream(self):
        p = self.make_repo("solo")
        r = rd.diagnose(p)
        self.assertTrue(levels(r, "원격 저장소가 연결되어 있지"))
        bare = os.path.join(self.root, "remote.git")
        self.git("init", "--bare", "-b", "main", bare)
        self.git("remote", "add", "origin", bare, cwd=p)
        self.assertIn(rd.WARN, levels(rd.diagnose(p), "추적(upstream)"))
        self.git("push", "-u", "origin", "main", cwd=p)
        self.assertIn(rd.OK, levels(rd.diagnose(p), "추적 관계"))

    def test_credentials_in_url_fail(self):
        p = self.make_repo("cred")
        self.git("remote", "add", "origin", "https://user:ghp_FAKE123@github.com/x/y.git", cwd=p)
        r = rd.diagnose(p)
        self.assertIn(rd.FAIL, levels(r, "계정·토큰"))
        self.assertNotIn("ghp_FAKE123", str(r))
        self.assertEqual(rd.overall(r), 2)

    def test_sensitive_tracked_and_untracked(self):
        p = self.make_repo("sens")
        with open(os.path.join(p, ".env"), "w") as f:
            f.write("K=1\n")
        with open(os.path.join(p, ".env.example"), "w") as f:
            f.write("K=\n")
        r = rd.diagnose(p)
        self.assertIn(rd.WARN, levels(r, "제외되지 않았"))
        self.assertNotIn(".env.example", str([c["detail"] for c in r["checks"] if "제외되지" in c["title"]]))
        self.git("add", ".env", cwd=p)
        self.git("commit", "-m", "oops", cwd=p)
        self.assertIn(rd.FAIL, levels(rd.diagnose(p), "이미 추적"))

    def test_nested_repo_warn(self):
        p = self.make_repo("outer")
        self.make_repo(os.path.join("outer", "inner"))
        self.assertIn(rd.WARN, levels(rd.diagnose(p), "또 다른 저장소"))

    def test_sync_marker(self):
        self.assertEqual(rd.sync_marker(r"C:\Users\a\SynologyDrive\01 Project\x"), "synologydrive")
        self.assertEqual(rd.sync_marker(r"C:\Users\a\OneDrive - Corp\x"), "onedrive")
        self.assertIsNone(rd.sync_marker(r"D:\GitProjects\x"))

    def test_report_markdown(self):
        p = self.make_repo("rep")
        out = os.path.join(self.root, "work", "doctor.md")
        code = rd.main([p, "--report", out])
        self.assertIn(code, (0, 1))
        with open(out, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("저장소 진단 결과", text)
        self.assertIn("종합", text)


@unittest.skipUnless(HAS_GIT, "git 필요")
class TestGitignore(GitSandbox):
    def run_main(self, args, answers=None):
        it = iter(answers or [])
        reader = (lambda _p: next(it)) if answers is not None else (lambda _p: "")
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = gc.main(args, reader=reader)
        return code, buf.getvalue()

    def remote_and_two_pcs(self):
        bare = os.path.join(self.root, "remote.git")
        self.git("init", "--bare", "-b", "main", bare)
        pc1 = self.make_repo("pc1")
        self.git("remote", "add", "origin", bare, cwd=pc1)
        self.git("push", "-u", "origin", "main", cwd=pc1)
        self.git("clone", bare, "pc2")
        return bare, pc1, os.path.join(self.root, "pc2")

    def test_missing_no_remote_create_yes(self):
        p = self.make_repo("p")
        with open(os.path.join(p, "main.py"), "w") as f:
            f.write("print(1)\n")
        st = gc.inspect(p)
        self.assertEqual(st["action"], "create")
        code, out = self.run_main([p, "--create", "--yes"])
        self.assertEqual(code, 0)
        text = open(os.path.join(p, ".gitignore"), encoding="utf-8").read()
        for rule in (".env", "*.pem", "__pycache__/", "confidential/"):
            self.assertIn(rule, text)
        self.assertNotIn("node_modules/", text)
        self.assertEqual(gc.inspect(p)["missing"], [])

    def test_other_pc_should_pull_not_create(self):
        _bare, pc1, pc2 = self.remote_and_two_pcs()
        code, _o = self.run_main([pc1, "--create", "--yes", "--commit", "--push"])
        self.assertEqual(code, 0)
        st = gc.inspect(pc2, do_fetch=True)
        self.assertEqual(st["action"], "pull")
        code, out = self.run_main([pc2, "--fetch", "--create", "--yes"])
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(os.path.join(pc2, ".gitignore")))
        self.assertIn("git pull", out)
        self.git("pull", "--ff-only", cwd=pc2)
        st = gc.inspect(pc2)
        self.assertTrue(st["tracked"])
        self.assertEqual(gc.overall(st), 0)

    def test_remote_newer_warns_pull(self):
        _bare, pc1, pc2 = self.remote_and_two_pcs()
        self.run_main([pc1, "--create", "--yes", "--commit", "--push"])
        self.git("pull", "--ff-only", cwd=pc2)
        with open(os.path.join(pc1, ".gitignore"), "a") as f:
            f.write("drafts/\n")
        self.git("commit", "-am", "more", cwd=pc1)
        self.git("push", cwd=pc1)
        st = gc.inspect(pc2, do_fetch=True)
        self.assertIn(gc.WARN, levels(st, "더 새롭습니다"))

    def test_merge_minimal_keeps_crlf_and_is_idempotent(self):
        p = self.make_repo("m")
        with open(os.path.join(p, ".gitignore"), "wb") as f:
            f.write(b"__pycache__/\r\n*.pyc\r\n")
        self.git("add", ".gitignore", cwd=p)
        self.git("commit", "-m", "gi", cwd=p)
        st = gc.inspect(p)
        self.assertIn(".env", [m[0] for m in st["missing"]])
        code, _o = self.run_main([p, "--merge", "--yes"])
        self.assertEqual(code, 0)
        raw = open(os.path.join(p, ".gitignore"), "rb").read()
        self.assertTrue(raw.startswith(b"__pycache__/\r\n*.pyc\r\n"))
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertEqual(gc.inspect(p)["missing"], [])
        self.run_main([p, "--merge", "--yes"])
        self.assertEqual(open(os.path.join(p, ".gitignore"), "rb").read(), raw)

    def test_crlf_only_difference_is_not_a_change(self):
        p = self.make_repo("c")
        with open(os.path.join(p, ".gitignore"), "w") as f:
            f.write(".env\n*.pem\n*.key\ncredentials.json\n~$*\nThumbs.db\n")
        self.git("add", ".gitignore", cwd=p)
        self.git("commit", "-m", "gi", cwd=p)
        bare = os.path.join(self.root, "r.git")
        self.git("init", "--bare", "-b", "main", bare)
        self.git("remote", "add", "origin", bare, cwd=p)
        self.git("push", "-u", "origin", "main", cwd=p)
        raw = open(os.path.join(p, ".gitignore"), "rb").read().replace(b"\n", b"\r\n")
        open(os.path.join(p, ".gitignore"), "wb").write(raw)
        self.assertFalse(levels(gc.inspect(p), "커밋하지 않았습니다"))

    def test_untracked_then_commit(self):
        p = self.make_repo("u")
        with open(os.path.join(p, ".gitignore"), "w") as f:
            f.write(".env\n*.pem\n*.key\ncredentials.json\n~$*\nThumbs.db\n")
        self.assertEqual(gc.inspect(p)["action"], "commit")
        code, out = self.run_main([p, "--commit", "--yes"])
        self.assertEqual(code, 0)
        self.assertTrue(gc.inspect(p)["tracked"])

    def test_tracked_file_now_ignored(self):
        p = self.make_repo("t")
        with open(os.path.join(p, ".env"), "w") as f:
            f.write("K=FAKE\n")
        self.git("add", ".env", cwd=p)
        self.git("commit", "-m", "oops", cwd=p)
        self.run_main([p, "--create", "--yes"])
        st = gc.inspect(p)
        self.assertIn(".env", st["tracked_ignored"])

    def test_interactive_answers(self):
        p = self.make_repo("i")
        # python? n / node? n / outputs? n / confidential? y / extra / confirm y
        code, out = self.run_main([p, "--create"], answers=["n", "n", "n", "y", "drafts/, *.hwp", "y"])
        self.assertEqual(code, 0)
        text = open(os.path.join(p, ".gitignore"), encoding="utf-8").read()
        self.assertIn("drafts/", text)
        self.assertIn("*.hwp", text)
        self.assertNotIn("__pycache__/", text)

    def test_interactive_decline_writes_nothing(self):
        p = self.make_repo("d")
        code, _o = self.run_main([p, "--create"], answers=["", "", "", "", "", "n"])
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(os.path.join(p, ".gitignore")))

    def test_bad_profile_and_not_repo(self):
        p = self.make_repo("b")
        self.assertEqual(self.run_main([p, "--create", "--yes", "--profile", "java"])[0], 2)
        plain = os.path.join(self.root, "plain")
        os.makedirs(plain)
        self.assertEqual(self.run_main([plain])[0], 2)


class TestCommands(unittest.TestCase):
    def test_new_powershell(self):
        lines = mc.build("new", r"D:\GitProjects\sample-project", "example-developer", "sample-project")
        text = "\n".join(lines)
        self.assertIn("New-Item -ItemType Directory -Force -Path 'D:\\GitProjects\\sample-project'", text)
        self.assertIn("git init -b 'main'", text)
        self.assertIn("git remote add origin 'https://github.com/example-developer/sample-project.git'", text)
        self.assertTrue(lines[-1].startswith("git push -u origin"))
        # 커밋이 remote add보다 먼저
        self.assertLess(text.index("git commit"), text.index("git remote add"))

    def test_clone_uses_parent_and_no_init(self):
        lines = mc.build("clone", r"D:\GitProjects\web-handbook", "example-developer", "web-handbook")
        text = "\n".join(lines)
        self.assertIn("Set-Location -LiteralPath 'D:\\GitProjects'", text)
        self.assertFalse([l for l in lines if l.startswith("git init") or l.startswith("git remote add")])

    def test_ssh_and_bash(self):
        lines = mc.build("existing", "/home/a/research tool", "example-developer", "research-tool",
                         protocol="ssh", shell="bash")
        text = "\n".join(lines)
        self.assertIn("git@github.com:example-developer/research-tool.git", text)
        self.assertIn("cd '/home/a/research tool'", text)

    def test_quote_escaping(self):
        self.assertEqual(mc.q("D:\\Kim's", "powershell"), "'D:\\Kim''s'")
        self.assertEqual(mc.q("/x/Kim's", "bash"), "'/x/Kim'\\''s'")

    def test_validation(self):
        bad = [("new", "D:\\x", "-bad", "r"), ("new", "D:\\x", "ok", "has space"),
               ("new", "D:\\x", "ok", "repo.git"), ("new", "", "ok", "r")]
        for s, p, o, r in bad:
            with self.assertRaises(mc.InputError):
                mc.build(s, p, o, r)
        with self.assertRaises(mc.InputError):
            mc.build("new", "D:\\x", "ok", "r", branch="my branch")
        mc.build("inspect", "D:\\x")  # 계정 없이도 됨

    def test_cli_exit_codes(self):
        self.assertEqual(mc.main(["inspect", "--path", "D:\\x"]), 0)
        self.assertEqual(mc.main(["new", "--path", "D:\\x", "--owner=-x", "--repo", "r"]), 2)


@unittest.skipUnless(HAS_GIT, "git 필요")
class TestLab(unittest.TestCase):
    def test_lab_reproduces_errors(self):
        root = tempfile.mkdtemp(prefix="labtest-")
        try:
            log = "\n".join(practice_lab.run(root))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        for msg in ["not a git repository", "remote origin already exists",
                    "src refspec main does not match any", "[rejected]",
                    "Not possible to fast-forward", "refusing to merge unrelated histories",
                    "set up to track"]:
            self.assertIn(msg, log)
        self.assertNotIn(root, log)


if __name__ == "__main__":
    unittest.main(verbosity=2)
