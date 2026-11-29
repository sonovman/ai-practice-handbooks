#!/usr/bin/env python3
"""test_jev_kit.py — Jev 키트 시험(네트워크 없이). 실행: python tools/test_jev_kit.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import jev_client as jc  # noqa: E402
import jev_lint as jl  # noqa: E402
import patent_screen as ps  # noqa: E402


def spec(name):
    with open(os.path.join(STARTER, "specs", name), encoding="utf-8") as f:
        return json.load(f)


class FakeResp:
    def __init__(self, body):
        self.body = body

    def read(self):
        return json.dumps(self.body).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestClient(unittest.TestCase):
    def test_payload_and_strip(self):
        qs = spec("hello.json")["questions"]
        p = jc.build_payload("hi", qs)
        self.assertEqual(p["model"], "jev-latest")
        stripped = jc.strip_local_keys(qs)
        self.assertNotIn("hint", json.dumps(stripped))
        self.assertEqual(set(stripped["team"]), {"type", "instructions", "criteria"})
        with self.assertRaises(ValueError):
            jc.build_payload("hi", {})

    def test_load_key_env_and_file(self):
        d = tempfile.mkdtemp()
        try:
            env = os.path.join(d, ".env")
            with open(env, "w") as f:
                f.write("# c\nTYPESAFE_API_KEY = 'abc123'\n")
            old = os.environ.pop("TYPESAFE_API_KEY", None)
            self.assertEqual(jc.load_key(env), "abc123")
            os.environ["TYPESAFE_API_KEY"] = "fromenv"
            self.assertEqual(jc.load_key(env), "fromenv")
        finally:
            os.environ.pop("TYPESAFE_API_KEY", None)
            if old:
                os.environ["TYPESAFE_API_KEY"] = old
            shutil.rmtree(d)

    def test_mock_shapes_and_determinism(self):
        qs = spec("hello.json")["questions"]
        st = "결제가 두 번 됐어요. 당장 환불해 주세요!"
        a = jc.mock_call(jc.build_payload(st, qs))
        b = jc.mock_call(jc.build_payload(st, qs))
        self.assertEqual(a, b)
        ans = a["answers"]
        self.assertNotIn("confidence", ans["is_urgent"])
        self.assertTrue(0 <= ans["is_urgent"]["noul"] <= 1)
        self.assertEqual(ans["team"]["choice"], "billing")
        self.assertAlmostEqual(sum(ans["team"]["probabilities"].values()), 1, places=2)
        self.assertTrue(0 <= ans["frustration"]["score"] <= 2)
        self.assertIn("legend", ans["frustration"])
        self.assertIn("실제 Jev 아님", a["model"])

    def test_call_retry_then_success(self):
        calls, slept = [], []

        def opener(req, timeout):
            calls.append(json.loads(req.data))
            self.assertEqual(req.get_header("Authorization"), "Bearer k")
            if len(calls) < 3:
                raise urllib.error.HTTPError(req.full_url, 529 if len(calls) == 1 else 429, "busy", {}, io.BytesIO(b""))
            return FakeResp({"answers": {"x": {"type": "noul", "noul": 0.9}}, "usage": {"input_tokens": 10}})

        p = jc.build_payload("s", {"x": {"type": "noul", "instructions": "i", "hint": "h"}})
        res = jc.call(p, "k", opener=opener, sleep=slept.append)
        self.assertEqual(res["answers"]["x"]["noul"], 0.9)
        self.assertEqual(slept, [1.0, 2.0])
        self.assertNotIn("hint", json.dumps(calls[0]))

    def test_call_errors(self):
        def opener(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b'{"error":"bad key"}'))
        p = jc.build_payload("s", {"x": {"type": "noul", "instructions": "i"}})
        with self.assertRaises(RuntimeError) as cm:
            jc.call(p, "k", opener=opener, sleep=lambda s: None)
        self.assertIn("401", str(cm.exception))
        with self.assertRaises(RuntimeError):
            jc.call(p, "", opener=opener)

    def test_cost(self):
        self.assertAlmostEqual(jc.est_cost(1_000_000), 0.042)
        self.assertEqual(jc.est_tokens("abcd" * 4), 4)

    def test_cli_dry_run(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = jc.main(["--spec", os.path.join(STARTER, "specs", "hello.json"), "--state", "안녕", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn('"model"', buf.getvalue())
        self.assertNotIn("hint", buf.getvalue())


class TestLint(unittest.TestCase):
    def levels(self, s):
        return [(lv, q) for lv, q, _m in jl.lint(s)]

    def test_shipped_specs_clean(self):
        for n in ("hello.json", "patent-screen.json"):
            self.assertFalse([r for r in jl.lint(spec(n)) if r[0] in ("ERROR", "WARN")], n)

    def test_bad_specs(self):
        s = {"questions": {
            "a": {"type": "noul", "instructions": "Count how many claims there are"},
            "b": {"type": "choice", "instructions": "x", "criteria": {"only": "one"}},
            "c": {"type": "score", "instructions": "x", "criteria": [str(i) for i in range(11)]},
            "d": {"type": "chat", "instructions": "x"},
            "e": {"type": "noul", "instructions": "A and B or C and D"},
            "f": {"type": "noul", "instructions": "x", "criteria": {"yes": "y"}}},
            "routing": {"keep_above": 1.5}}
        lv = self.levels(s)
        self.assertIn(("WARN", "a"), lv)
        self.assertIn(("WARN", "b"), lv)
        self.assertIn(("ERROR", "c"), lv)
        self.assertIn(("ERROR", "d"), lv)
        self.assertIn(("WARN", "e"), lv)
        self.assertIn(("ERROR", "f"), lv)
        self.assertIn(("ERROR", "routing"), lv)
        self.assertIn(("INFO", "-"), lv)

    def test_counter_rotating_not_math(self):
        s = {"questions": {"o": {"type": "score", "instructions": "dual counter-rotating rotors", "criteria": ["a", "b"]}}}
        self.assertFalse([r for r in jl.lint(s) if r[0] == "WARN"])


class TestScreen(unittest.TestCase):
    def test_decide_and_domain(self):
        r = ps.DEFAULT_ROUTING
        self.assertEqual(ps.decide({"in_scope": {"noul": 0.1}}, r), "제외(노이즈)")
        self.assertEqual(ps.decide({"in_scope": {"noul": 0.9}, "overlap": {"score": 1.8}}, r), "변리사 우선 검토")
        self.assertEqual(ps.decide({"in_scope": {"noul": 0.9}, "overlap": {"score": 0.4}}, r), "포함")
        self.assertEqual(ps.decide({"in_scope": {"noul": 0.5}}, r), "사람 확인(애매)")
        self.assertEqual(ps.decide({}, r), "사람 확인(애매)")
        td = {"choice": "x", "confidence": 0.9}
        self.assertEqual(ps.domain_of({"tech_domain": td, "domain_fits": {"noul": 0.9}}, r), "x")
        self.assertEqual(ps.domain_of({"tech_domain": td, "domain_fits": {"noul": 0.2}}, r), "미분류(확인)")
        self.assertEqual(ps.domain_of({"tech_domain": dict(td, confidence=0.1)}, r), "미분류(확인)")

    def test_state_trim_and_reverse(self):
        st = ps.make_state({"t": "가" * 50, "a": ""}, {"title": "t", "abstract": "a"}, 10)
        self.assertEqual(st, {"title": "가" * 10})
        qs = spec("patent-screen.json")["questions"]
        rv = ps.reversed_choice(qs, "tech_domain")
        self.assertEqual(list(rv["tech_domain"]["criteria"])[0], list(qs["tech_domain"]["criteria"])[-1])

    def test_mock_pipeline_end_to_end(self):
        d = tempfile.mkdtemp()
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = ps.main([os.path.join(STARTER, "data", "sample-patents.csv"), "--spec",
                                os.path.join(STARTER, "specs", "patent-screen.json"), "--mock", "--out", d, "--order-check", "3"])
            self.assertEqual(code, 0)
            rep = open(os.path.join(d, "screen-report.md"), encoding="utf-8").read()
            self.assertIn("모의(mock)", rep)
            self.assertIn("침해·무효 판단이 아닙니다", rep)
            import csv
            rows = list(csv.DictReader(open(os.path.join(d, "screen-result.csv"), encoding="utf-8-sig")))
            self.assertEqual(len(rows), 12)
            by = {r["번호"]: r["판정"] for r in rows}
            self.assertEqual(by["예시-0001"], "변리사 우선 검토")
            self.assertEqual(by["예시-0009"], "제외(노이즈)")
            self.assertEqual(rows[0]["판정"], "변리사 우선 검토")
            self.assertEqual(sum(1 for r in rows if r.get("순서점검")), 3)
        finally:
            shutil.rmtree(d)

    def test_cp949_csv(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "x.csv")
            with open(p, "w", encoding="cp949", newline="") as f:
                f.write("번호,발명의명칭\nA,드론\n")
            self.assertEqual(ps.read_rows(p)[0]["발명의명칭"], "드론")
        finally:
            shutil.rmtree(d)

    def test_caller_injection_real_shape(self):
        def fake(st, qs):
            return {"answers": {"in_scope": {"type": "noul", "noul": 0.95},
                                "overlap": {"type": "score", "score": 1.9, "confidence": 0.7},
                                "tech_domain": {"type": "choice", "choice": "aerodynamic_control", "confidence": 0.8},
                                "domain_fits": {"type": "noul", "noul": 0.9}}, "usage": {"input_tokens": 100}}
        recs, tok, mm, r = ps.screen([{"번호": "X", "발명의명칭": "t", "요약": "a", "대표청구항": "c"}],
                                     spec("patent-screen.json"), caller=fake)
        self.assertEqual(recs[0]["판정"], "변리사 우선 검토")
        self.assertEqual(recs[0]["기술분야"], "aerodynamic_control")
        self.assertEqual(tok, 100)


class TestStarter(unittest.TestCase):
    def test_skill_and_gitignore(self):
        with open(os.path.join(STARTER, ".agents", "skills", "jev-screening", "SKILL.md"), encoding="utf-8") as f:
            head = f.read().split("---")[1]
        self.assertIn("name: jev-screening", head)
        desc = [l for l in head.splitlines() if l.startswith("description:")][0][12:].strip()
        self.assertLessEqual(len(desc), 200)
        self.assertIn(".env", open(os.path.join(STARTER, ".gitignore")).read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
