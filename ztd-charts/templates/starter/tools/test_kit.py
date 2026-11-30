#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_kit.py — table_to_spec · spec_lint · make_dashboard 시험 (표준 라이브러리만, 인터넷 불필요)
실행: python tools/test_kit.py
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import table_to_spec as ts  # noqa: E402
import spec_lint as sl  # noqa: E402
import make_dashboard as md  # noqa: E402


def quiet(fn, *a):
    o, e = io.StringIO(), io.StringIO()
    with redirect_stdout(o), redirect_stderr(e):
        code = fn(*a)
    return code, o.getvalue() + e.getvalue()


class TableTests(unittest.TestCase):
    def test_01_tsv_numbers(self):
        head, rows = ts.parse_table("부서\t달성률(%)\n글로벌\t118%\n커머스\t1,040\n신사업\t-8.5\n")
        self.assertEqual(head, ["부서", "달성률(%)"])
        self.assertEqual([r["달성률(%)"] for r in rows], [118, 1040, -8.5])

    def test_02_csv_and_blank(self):
        head, rows = ts.parse_table("a,b\nx,1\n\ny,\n")
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[1]["b"])

    def test_03_bar_uses_x_y(self):
        h, r = ts.parse_table("부서\t값\nA\t3\nB\t9\n")
        spec, w = ts.build(h, r, "bar")
        self.assertEqual(spec["encoding"], {"x": "부서", "y": "값"})
        self.assertEqual(spec["options"]["highlight"], "B")
        self.assertTrue(any("강조" in x for x in w))

    def test_04_donut_uses_label_value(self):
        h, r = ts.parse_table("채널\t건수\n검색\t420\nSNS\t280\n")
        spec, _ = ts.build(h, r, "donut", highlight="검색")
        self.assertEqual(spec["encoding"], {"label": "채널", "value": "건수"})

    def test_05_waterfall_totals(self):
        h, r = ts.parse_table("항목\t금액\n전분기\t1000\n신규\t350\n이탈\t-120\n")
        spec, _ = ts.build(h, r, "waterfall", total_first=True, total_last="당분기")
        self.assertEqual(spec["encoding"]["type"], "kind")
        self.assertEqual(spec["data"][0]["kind"], "total")
        self.assertEqual(spec["data"][-1], {"항목": "당분기", "kind": "total"})
        self.assertEqual(spec["options"]["highlight"], "신규")  # 합계 행은 강조 후보에서 제외

    def test_06_timeline_and_sankey(self):
        h, r = ts.parse_table("단계\t시작\t끝\n개발\t2026-11-20\t2026-12-15\n")
        spec, _ = ts.build(h, r, "timeline", highlight="개발")
        self.assertEqual(spec["encoding"], {"label": "단계", "start": "시작", "end": "끝"})
        h, r = ts.parse_table("from\tto\tn\n방문\t가입\t1200\n가입\t결제\t300\n")
        spec, _ = ts.build(h, r, "sankey", highlight="결제")
        self.assertEqual(spec["encoding"], {"source": "from", "target": "to", "value": "n"})

    def test_07_errors(self):
        h, r = ts.parse_table("a\tb\nx\ty\n")
        with self.assertRaises(ValueError):
            ts.build(h, r, "bar")  # 숫자 열 없음
        with self.assertRaises(ValueError):
            ts.build(h, r, "nope")
        with self.assertRaises(ValueError):
            ts.parse_table("a\ta\n1\t2\n")

    def test_08_highlight_missing_and_unit(self):
        h, r = ts.parse_table("a\tb\nx\t1\n")
        spec, w = ts.build(h, r, "pie", highlight="없음", unit="%")
        self.assertTrue(any("없습니다" in x for x in w))
        self.assertEqual(spec["card"]["subtitle"], "단위: %")

    def test_09_cli_writes_file(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "t.tsv")
        open(src, "w", encoding="utf-8").write("부서\t값\nA\t1\nB\t2\n")
        out = os.path.join(d, "s.json")
        code, _ = quiet(ts.main, [src, "--type", "line", "--out", out])
        self.assertEqual(code, 0)
        self.assertEqual(json.load(open(out, encoding="utf-8"))["encoding"]["x"], "부서")


class LintTests(unittest.TestCase):
    def test_11_draft_mistakes_caught(self):
        e, _ = sl.lint_spec({"type": "bar", "data": [{"d": "A", "v": 1}], "encoding": {"label": "d", "value": "v"}}, "s")
        self.assertTrue(any("x, 값 열을 y" in x for x in e))

    def test_12_waterfall_isTotal(self):
        spec = {"type": "waterfall", "data": [{"s": "끝", "a": 9, "isTotal": True}], "encoding": {"label": "s", "value": "a"},
                "card": {"takeaway": "x"}}
        e, w = sl.lint_spec(spec, "s")
        self.assertTrue(any("isTotal" in x for x in e))
        self.assertTrue(any("encoding.type" in x for x in w))

    def test_13_good_specs_clean(self):
        code, out = quiet(sl.main, [os.path.join(STARTER, "examples", "specs", "*.json")])
        self.assertEqual(code, 0, out)

    def test_14_html_checks(self):
        page = ('<div data-ztd-chart>{ "type": "donut", "data": [{"k":"a","v":1}], "encoding": {"label":"k","value":"v"},'
                ' "options": {"highlight":"a"}, "card": {"takeaway":"a가 전부"} }</div>'
                '<div data-ztd-chart>{ bad json }</div><div class="takeaway">x</div>'
                '<script src="https://cdn.jsdelivr.net/gh/stanlee7/ztd-charts-html@main/dist/ztd-charts-html.js"></script>')
        e, w = sl.lint_html(page, "p")
        self.assertEqual(len(e), 1)
        self.assertTrue(any("@main" in x for x in w))
        self.assertTrue(any("takeaway div" in x for x in w))
        e2, w2 = sl.lint_html('<script src="https://cdn.jsdelivr.net/gh/a/b@7b84d76d6c2d/dist/x.js"></script>', "p")
        self.assertFalse(any("고정되지" in x for x in w2))

    def test_15_highlight_not_in_data_and_many(self):
        _, w = sl.lint_spec({"type": "pie", "data": [{"k": "a", "v": 1}], "encoding": {"label": "k", "value": "v"},
                             "options": {"highlight": ["a", "b"]}, "card": {"takeaway": "t"}}, "s")
        self.assertTrue(any("2개" in x for x in w))
        _, w = sl.lint_spec({"type": "pie", "data": [{"k": "a", "v": 1}], "encoding": {"label": "k", "value": "v"},
                             "options": {"highlight": "z"}, "card": {"takeaway": "가" * 40}}, "s")
        self.assertTrue(any("데이터에 없" in x for x in w) and any("40자" in x for x in w))

    def test_16_draft_folder_exit_2(self):
        code, out = quiet(sl.main, [os.path.join(STARTER, "examples", "draft-mistakes", "*")])
        self.assertEqual(code, 2)
        self.assertIn("isTotal", out)


class DashTests(unittest.TestCase):
    def test_21_dashboard_roundtrip(self):
        d = tempfile.mkdtemp()
        out = os.path.join(d, "dash.html")
        code, msg = quiet(md.main, [os.path.join(STARTER, "examples", "specs", "*.json"), "--title", "보고 <A&B>", "--out", out])
        self.assertEqual(code, 0)
        page = open(out, encoding="utf-8").read()
        self.assertEqual(page.count("<div data-ztd-chart>"), 5)
        self.assertIn("보고 &lt;A&amp;B&gt;", page)
        self.assertIn('<script src="ztd-charts-html.js">', page)
        self.assertIn("ztd-charts-html.js 가 없습니다", msg)
        e, w = sl.lint_html(page, "dash")   # 만든 대시보드는 점검을 통과해야 함
        self.assertEqual(e, [])
        self.assertEqual(w, [])

    def test_22_html_escaping_keeps_json(self):
        h = md.card_html({"type": "pie", "data": [{"k": "<b>&"}]}, "x.json")
        self.assertNotIn("<b>", h)
        import html as H
        inner = h.split("<div data-ztd-chart>\n", 1)[1].rsplit("\n</div>", 1)[0]
        self.assertEqual(json.loads(H.unescape(inner))["data"][0]["k"], "<b>&")


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    print("\n시험 %d개 — %s" % (r.testsRun, "모두 통과" if r.wasSuccessful() else "실패 있음"))
    sys.exit(0 if r.wasSuccessful() else 1)
