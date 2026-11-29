#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""키트 시험 — pseudonym · api_request · project_check.  실행: python tools/test_kit.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import api_request  # noqa: E402
import project_check  # noqa: E402
import pseudonym  # noqa: E402

CSV = "번호,이름,성별,행동 키워드\n1,김하늘,여,발표\n2,이바다,남,질문\n3,김하,여,배려\n"


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(*a, **k)
    return code, out.getvalue(), err.getvalue()


class PseudonymTests(unittest.TestCase):
    def test_roundtrip_and_overlap(self):
        m = {"prefix": "학생", "real_to_alias": {}}
        masked, n = pseudonym.mask_csv(CSV, "이름", m)
        self.assertEqual(n, 3)
        self.assertNotIn("김하늘", masked)
        self.assertIn("학생01", masked)
        t = pseudonym.mask_text("김하늘은 김하와 함께 발표했다", m)
        self.assertEqual(t, "학생01은 학생03와 함께 발표했다")  # 긴 이름 먼저
        self.assertEqual(pseudonym.unmask_text(t, m), "김하늘은 김하와 함께 발표했다")
        self.assertEqual(pseudonym.leftover_names(t, m), [])

    def test_missing_column(self):
        with self.assertRaises(KeyError):
            pseudonym.mask_csv(CSV, "성명", {"prefix": "학생", "real_to_alias": {}})

    def test_cli_map_persists(self):
        d = tempfile.mkdtemp()
        try:
            src, mp, out = os.path.join(d, "s.csv"), os.path.join(d, "m.json"), os.path.join(d, "o.csv")
            write(src, CSV)
            self.assertEqual(quiet(pseudonym.main, ["mask", src, "--map", mp, "-o", out])[0], 0)
            with open(mp, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["real_to_alias"]["이바다"], "학생02")
            code, o, _ = quiet(pseudonym.main, ["unmask", "학생02는 질문을 많이 한다", "--map", mp])
            self.assertIn("이바다는", o)
        finally:
            shutil.rmtree(d)

    def test_skill_copy_is_current(self):
        cp = os.path.join(STARTER, ".agents", "skills", "beginner-app-builder", "scripts", "pseudonym.py")
        with open(cp, "rb") as a, open(os.path.join(HERE, "pseudonym.py"), "rb") as b:
            self.assertEqual(a.read(), b.read())


class FakeResp:
    def __init__(self, data):
        self.data = json.dumps(data).encode("utf-8")

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.sys = os.path.join(self.d, "sys.md")
        write(self.sys, "너는 초안 도우미다.")
        self.map = os.path.join(self.d, "m.json")
        write(self.map, json.dumps({"prefix": "학생", "real_to_alias": {"김하늘": "학생01"}}, ensure_ascii=False))
        self.env = dict(os.environ)

    def tearDown(self):
        shutil.rmtree(self.d)
        os.environ.clear()
        os.environ.update(self.env)

    def test_payload_uses_max_output_tokens(self):
        p = api_request.build_payload("some-model", "sys", "hi", 1000, "low")
        self.assertEqual(p["max_output_tokens"], 1000)
        self.assertNotIn("max_tokens", p)
        self.assertEqual(p["reasoning"], {"effort": "low"})

    def test_too_small_or_no_model(self):
        with self.assertRaises(ValueError):
            api_request.build_payload("m", "s", "i", 50)
        with self.assertRaises(ValueError):
            api_request.build_payload(None, "s", "i", 1000)

    def test_preview_blocks_real_name(self):
        code, _, err = quiet(api_request.main, ["--model", "m", "--system", self.sys,
                                                "--input", "김하늘: 발표", "--map", self.map])
        self.assertEqual(code, 2)
        self.assertIn("실명", err)

    def test_preview_masks_key_and_sends_nothing(self):
        os.environ["OPENAI_API_KEY"] = "sk-FAKE-SECRET-1234567890abcdef"
        calls = []
        code, out, _ = quiet(api_request.main, ["--model", "m", "--system", self.sys, "--input", "학생01: 발표",
                                                "--map", self.map], opener=lambda *a, **k: calls.append(1))
        self.assertEqual(code, 0)
        self.assertNotIn("SECRET", out)
        self.assertIn("미리보기", out)
        self.assertEqual(calls, [])

    def test_send_with_fake_opener(self):
        os.environ["OPENAI_API_KEY"] = "sk-FAKE-SECRET-1234567890abcdef"
        seen = {}

        def opener(req, timeout=60):
            seen["url"] = req.full_url
            seen["auth"] = req.headers.get("Authorization")
            seen["body"] = json.loads(req.data.decode("utf-8"))
            return FakeResp({"output": [{"content": [{"type": "output_text", "text": "학생01은 발표를 즐긴다."}]}],
                             "usage": {"input_tokens": 30, "output_tokens": 12}})
        code, out, _ = quiet(api_request.main, ["--model", "m", "--system", self.sys, "--input", "학생01: 발표",
                                                "--send"], opener=opener)
        self.assertEqual(code, 0)
        self.assertTrue(seen["url"].endswith("/v1/responses"))
        self.assertTrue(seen["auth"].startswith("Bearer sk-"))
        self.assertIn("max_output_tokens", seen["body"])
        self.assertIn("학생01은 발표를 즐긴다.", out)

    def test_extract_output_text_field(self):
        self.assertEqual(api_request.extract_text({"output_text": "가"}), "가")


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "student-app")
        os.makedirs(self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def run_check(self, path=None):
        r = project_check.check(path or self.p)
        return r, r.text("x")

    def test_kit_starter_ok(self):
        r, t = self.run_check(STARTER)
        self.assertNotEqual(r.code, project_check.FAIL, t)
        self.assertIn("예제 폴더", t)

    def test_bad_folder_name(self):
        p = os.path.join(self.d, "초등 1학년.앱")
        os.makedirs(p)
        t = self.run_check(p)[1]
        self.assertIn("한글", t)
        self.assertIn("띄어쓰기", t)
        self.assertIn("마침표", t)

    def test_hardcoded_key_fails(self):
        write(os.path.join(self.p, "main.js"), "const key = 'sk-proj-" + "abcdefghijklmnopqrstuvwxyz123456';\n")
        r, t = self.run_check()
        self.assertEqual(r.code, project_check.FAIL)
        self.assertIn("main.js:1", t)

    def test_env_not_ignored(self):
        write(os.path.join(self.p, ".env"), "OPENAI_API_KEY=x\n")
        r, t = self.run_check()
        self.assertEqual(r.code, project_check.FAIL)

    def test_pii_csv_outside_data(self):
        write(os.path.join(self.p, "students.csv"), "번호,이름,생년월일\n1,가,2019-01-01\n")
        t = self.run_check()[1]
        self.assertIn("students.csv", t)
        write(os.path.join(self.p, ".gitignore"), "data/*\n.env\n")
        os.makedirs(os.path.join(self.p, "data"))
        os.replace(os.path.join(self.p, "students.csv"), os.path.join(self.p, "data", "students.csv"))
        self.assertIn("Git에 올라갈 개인정보 CSV 없음", self.run_check()[1])

    def test_home_fails(self):
        r = project_check.check(os.path.expanduser("~"))
        self.assertEqual(r.code, project_check.FAIL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
