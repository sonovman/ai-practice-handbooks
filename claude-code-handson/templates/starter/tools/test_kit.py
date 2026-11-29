#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키트 시험 — md2docx · stop_check 훅 · cc_doctor.  실행: python tools/test_kit.py"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cc_doctor  # noqa: E402
import md2docx  # noqa: E402

HOOK = os.path.join(STARTER, ".claude", "hooks", "stop_check.py")
MD = """---
marp: true
---
# 제목 하나

첫 문단 **굵게** 와 `코드` 그리고 [링크](https://example.com).
이어지는 줄.

## 표
| 구분 | 값 |
|---|---|
| 가 | 1 |
| 나 & 다 | <2> |

- 글머리 1
- 글머리 2
  - 하위
1. 번호 1
2. 번호 2

> 인용문

```python
print("hi")
```
"""


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


class Md2DocxTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_docx_is_valid_zip_and_xml(self):
        out = os.path.join(self.d, "a.docx")
        st = md2docx.write_docx(MD, out)
        self.assertEqual(st["headings"], 2)
        self.assertEqual(st["tables"], 1)
        self.assertEqual(st["list_items"], 5)
        self.assertEqual(st["code_blocks"], 1)
        with zipfile.ZipFile(out) as z:
            names = set(z.namelist())
            for need in ("[Content_Types].xml", "word/document.xml", "word/styles.xml", "word/numbering.xml", "_rels/.rels"):
                self.assertIn(need, names)
            for n in names:
                if n.endswith(".xml") or n.endswith(".rels"):
                    xml.dom.minidom.parseString(z.read(n))  # 문법 오류면 예외
            doc = z.read("word/document.xml").decode("utf-8")
        self.assertIn("제목 하나", doc)
        self.assertIn("나 &amp; 다", doc)
        self.assertIn("&lt;2&gt;", doc)
        self.assertIn("링크(https://example.com)", doc)
        self.assertNotIn("marp: true", doc)

    def test_cli(self):
        p = os.path.join(self.d, "r.md")
        write(p, "# 보고서\n\n본문\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(md2docx.main([p]), 0)
        self.assertTrue(os.path.isfile(os.path.join(self.d, "r.docx")))

    def test_skill_copy_is_current(self):
        for base in (".claude", ".agents"):
            cp = os.path.join(STARTER, base, "skills", "md-office", "scripts", "md2docx.py")
            with open(cp, "rb") as a, open(os.path.join(HERE, "md2docx.py"), "rb") as b:
                self.assertEqual(a.read(), b.read(), cp)


class StopHookTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.flag = os.path.join(self.d, "ok.flag")
        # 'ok.flag'가 있으면 통과하는 가짜 시험
        write(os.path.join(self.d, "fake_test.py"),
              "import os,sys\nprint('시험 실행')\nsys.exit(0 if os.path.exists('ok.flag') else 1)\n")
        write(os.path.join(self.d, ".claude", "hooks", "test-command.txt"),
              f"# 주석\n{sys.executable} fake_test.py\n")

    def tearDown(self):
        shutil.rmtree(self.d)

    def hook(self, payload, *extra):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.d)
        r = subprocess.run([sys.executable, HOOK, *extra], input=json.dumps(payload), capture_output=True,
                           text=True, env=env, encoding="utf-8")
        return r.returncode, r.stderr

    def test_fail_then_cap_then_pass(self):
        code, err = self.hook({"session_id": "s1", "stop_hook_active": False})
        self.assertEqual(code, 2)
        self.assertIn("1/3", err)
        self.assertEqual(self.hook({"session_id": "s1", "stop_hook_active": True})[0], 2)
        self.assertEqual(self.hook({"session_id": "s1", "stop_hook_active": True})[0], 2)
        # 연속 3회 실패 후에는 무한 반복 대신 멈추게 둔다
        self.assertEqual(self.hook({"session_id": "s1", "stop_hook_active": True})[0], 0)
        with open(os.path.join(self.d, "work", "hook-log.txt"), encoding="utf-8") as f:
            self.assertIn("사람 확인 필요", f.read())
        write(self.flag, "")
        self.assertEqual(self.hook({"session_id": "s1", "stop_hook_active": False})[0], 0)

    def test_new_turn_resets_count(self):
        for active in (False, True, True):
            self.hook({"session_id": "s2", "stop_hook_active": active})
        code, err = self.hook({"session_id": "s2", "stop_hook_active": False})
        self.assertEqual(code, 2)
        self.assertIn("1/3", err)

    def test_no_command_passes(self):
        os.remove(os.path.join(self.d, ".claude", "hooks", "test-command.txt"))
        self.assertEqual(self.hook({"session_id": "s3"})[0], 0)


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "study-cc")
        os.makedirs(self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def msgs(self):
        r = cc_doctor.check(self.p)
        return r, r.text(self.p)

    def test_kit_starter_has_no_failures(self):
        r = cc_doctor.check(STARTER)
        self.assertNotEqual(r.code, cc_doctor.FAIL, r.text(STARTER))
        t = r.text(STARTER)
        self.assertIn("permissions.deny에 .env 읽기 차단 있음", t)
        self.assertIn("weekly-report: 머리말 정상", t)

    def test_env_not_ignored_fails(self):
        write(os.path.join(self.p, ".env"), "KEY=1")
        r, t = self.msgs()
        self.assertEqual(r.code, cc_doctor.FAIL)
        self.assertIn(".gitignore에 없음", t)

    def test_claude_md_rule_without_deny_warns(self):
        write(os.path.join(self.p, "CLAUDE.md"), "# 규칙\n- .env 파일은 절대 열람하지 말 것\n")
        r, t = self.msgs()
        self.assertIn("강제되지 않음", t)

    def test_agents_md_not_imported(self):
        write(os.path.join(self.p, "CLAUDE.md"), "# 규칙\n")
        write(os.path.join(self.p, "AGENTS.md"), "# 공통\n")
        self.assertIn("@AGENTS.md", self.msgs()[1])

    def test_bypass_and_broad_allow(self):
        write(os.path.join(self.p, ".claude", "settings.json"),
              json.dumps({"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash(*)"]}}))
        r, t = self.msgs()
        self.assertEqual(r.code, cc_doctor.FAIL)
        self.assertIn("통째 허용", t)

    def test_bad_json(self):
        write(os.path.join(self.p, ".claude", "settings.json"), '{"permissions": {,}}')
        self.assertIn("JSON 문법 오류", self.msgs()[1])

    def test_skill_wrong_tool_names(self):
        write(os.path.join(self.p, ".claude", "skills", "weekly-report", "SKILL.md"),
              "---\nname: weekly-report\ndescription: 주간 보고서를 쓸 때 호출된다.\nallowed-tools: FileEdit, View\n---\n1. 쓴다\n")
        t = self.msgs()[1]
        self.assertIn("FileEdit", t)
        self.assertIn("미리 허락", t)

    def test_skill_double_nested(self):
        write(os.path.join(self.p, ".claude", "skills", "x", "x", "SKILL.md"), "---\nname: x\n---\n")
        self.assertIn("한 겹 더", self.msgs()[1])

    def test_missing_hook_file(self):
        write(os.path.join(self.p, ".claude", "settings.json"), json.dumps(
            {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python",
                                            "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/none.py"]}]}]}}))
        r, t = self.msgs()
        self.assertEqual(r.code, cc_doctor.FAIL)

    def test_home_dir_fails(self):
        r = cc_doctor.check(os.path.expanduser("~"))
        self.assertIn("작업 전용 폴더가 아님", r.text("~"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
