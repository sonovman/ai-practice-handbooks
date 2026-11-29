#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키트 시험 — codex_doctor · sprite_sheet · 예제 게임 파일.  실행: python tools/test_kit.py"""
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import codex_doctor as cd  # noqa: E402
import sprite_sheet  # noqa: E402


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "codex-study")
        self.home = os.path.join(self.d, "codexhome")
        os.makedirs(self.p)
        os.makedirs(self.home)

    def tearDown(self):
        shutil.rmtree(self.d)

    def t(self):
        r = cd.check(self.p, self.home)
        return r, r.text("x")

    def test_kit_starter_no_fail(self):
        r = cd.check(STARTER, self.home)
        self.assertNotEqual(r.code, cd.FAIL, r.text("kit"))
        txt = r.text("kit")
        self.assertIn("vibe-game-builder: 머리말 정상", txt)
        self.assertIn("mail-draft-only: 머리말 정상", txt)

    def test_singular_agent_md_fails(self):
        write(os.path.join(self.p, "agent.md"), "# 규칙\n")
        r, txt = self.t()
        self.assertEqual(r.code, cd.FAIL)
        self.assertIn("복수형", txt)

    def test_case_variant_warns(self):
        write(os.path.join(self.p, "Agents.md"), "# 규칙\n")
        names = os.listdir(self.p)
        if "AGENTS.md" in names:  # 대소문자를 가리지 않는 파일 시스템
            self.skipTest("case-insensitive FS")
        self.assertIn("대소문자", self.t()[1])

    def test_agents_md_too_big(self):
        write(os.path.join(self.p, "AGENTS.md"), "가" * 12000)
        self.assertIn("32KiB", self.t()[1])

    def test_loose_skill_file(self):
        write(os.path.join(self.p, "skill-vibe-coding.md"), "# 스킬\n")
        write(os.path.join(self.p, ".agents", "skills", "skill-document.md"), "# 스킬\n")
        txt = self.t()[1]
        self.assertIn("낱장 스킬 파일", txt)
        self.assertIn("skill-document/SKILL.md", txt)

    def test_skill_name_mismatch(self):
        write(os.path.join(self.p, ".agents", "skills", "game", "SKILL.md"),
              "---\nname: vibe-game\ndescription: 게임 만들 때 사용\n---\n1.\n")
        r, txt = self.t()
        self.assertEqual(r.code, cd.FAIL)

    @unittest.skipIf(cd.tomllib is None, "Python 3.11+ 필요")
    def test_config_danger_and_untrusted(self):
        write(os.path.join(self.home, "config.toml"),
              'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n')
        r, txt = self.t()
        self.assertEqual(r.code, cd.FAIL)
        self.assertIn("danger-full-access", txt)
        write(os.path.join(self.home, "config.toml"), 'approval_policy = "untrusted"\n')
        self.assertIn("더 이상 지원하지 않", self.t()[1])

    @unittest.skipIf(cd.tomllib is None, "Python 3.11+ 필요")
    def test_config_syntax_and_secret(self):
        write(os.path.join(self.home, "config.toml"), 'model = "x\n')
        self.assertIn("TOML 문법 오류", self.t()[1])
        tok = "ghp_" + "A" * 36
        write(os.path.join(self.home, "config.toml"),
              f'[mcp_servers.gh]\ncommand = "gh-mcp"\nenv = {{ GITHUB_TOKEN = "{tok}" }}\n')
        r, txt = self.t()
        self.assertEqual(r.code, cd.FAIL)
        self.assertIn("MCP 서버 'gh'", txt)

    @unittest.skipIf(cd.tomllib is None, "Python 3.11+ 필요")
    def test_example_config_is_valid_and_safe(self):
        shutil.copy(os.path.join(STARTER, "examples", "config.toml"), os.path.join(self.home, "config.toml"))
        r, txt = self.t()
        self.assertIn("문법 정상", txt)
        self.assertIn("workspace-write", txt)
        self.assertIn("상태줄 항목", txt)

    def test_env_not_ignored(self):
        write(os.path.join(self.p, ".env"), "OPENAI_API_KEY=x\n")
        self.assertEqual(self.t()[0].code, cd.FAIL)

    def test_home_dir_fails(self):
        self.assertEqual(cd.check(os.path.expanduser("~"), self.home).code, cd.FAIL)


def png_info(b):
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    w, h, depth, ctype = struct.unpack(">IIBB", b[16:26])
    i, data = 8, b""
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        tag = b[i + 4:i + 8]
        if tag == b"IDAT":
            data += b[i + 8:i + 8 + n]
        i += 12 + n
    return w, h, depth, ctype, zlib.decompress(data)


class SpriteTests(unittest.TestCase):
    def test_sheet_png_valid(self):
        b = sprite_sheet.png_bytes(sprite_sheet.sheet(4))
        w, h, depth, ctype, raw = png_info(b)
        self.assertEqual((w, h, depth, ctype), (256, 64, 8, 6))
        self.assertEqual(len(raw), h * (1 + w * 4))

    def test_frames_differ(self):
        fr = sprite_sheet.frames((47, 128, 237))
        self.assertEqual(len(fr), 4)
        self.assertNotEqual(fr[0], fr[1])
        self.assertNotEqual(fr[1], fr[3])

    def test_skill_script_copy_current(self):
        cp = os.path.join(STARTER, ".agents", "skills", "vibe-game-builder", "scripts", "sprite_sheet.py")
        with open(cp, "rb") as a, open(os.path.join(HERE, "sprite_sheet.py"), "rb") as b:
            self.assertEqual(a.read(), b.read())


class GameFileTests(unittest.TestCase):
    def test_game_has_infinite_map_and_flip(self):
        p = os.path.join(STARTER, "examples", "survivor-game", "index.html")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertIn("ctx.scale(s.facing, 1)", s)
        self.assertIn("FRAMES = 4", s)
        self.assertNotIn("Math.min(s.x", s)  # 좌표 제한 없음
        self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(p), "hero.png")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
