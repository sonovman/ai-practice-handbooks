#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_kit.py — source_gate.py · gn_api.py 시험 (표준 라이브러리만, 인터넷 불필요)

gn_api.py 시험은 공식 API의 경로·헤더·상태 흐름을 흉내 낸 '모의 서버'를 내 PC 안에 띄워 확인합니다.
실행: python tools/test_kit.py
"""
import io
import json
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import source_gate as sg  # noqa: E402
import gn_api  # noqa: E402

STARTER = os.path.dirname(HERE)


# ---------------- 모의 서버 ----------------
class Fake(BaseHTTPRequestHandler):
    store = {}

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _auth(self):
        if self.headers.get("Authorization") != "Bearer T" or self.headers.get("x-goog-user-project") != "p1":
            self._send(401, {"error": {"code": 401, "message": "missing auth or project"}})
            return False
        if self.store.get("workspace"):
            self._send(403, {"error": {"status": "PERMISSION_DENIED", "message": "WORKSPACE_ACCOUNT_NOT_SUPPORTED"}})
            return False
        return True

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n)

    def do_POST(self):
        if not self._auth():
            return
        s = self.store
        raw = self._body()
        path = self.path.split("?")[0]
        if path == "/v1/notebooks":
            s["nb"] = s.get("nb", 0) + 1
            name = "notebooks/nb%d" % s["nb"]
            s.setdefault("notebooks", []).append({"name": name, "displayName": json.loads(raw)["display_name"]})
            return self._send(200, {"name": name})
        if path.startswith("/upload/v1/") and path.endswith("/sources:upload"):
            s.setdefault("uploads", []).append({"ctype": self.headers.get("Content-Type"), "len": len(raw),
                                                 "query": self.path.split("?", 1)[1]})
            return self._new_source(path[len("/upload/v1/"):-len("/sources:upload")], "upload", wrap=True)
        if path.endswith("/sources"):
            body = json.loads(raw)
            s.setdefault("bodies", []).append(body)
            url = (body.get("web_content") or {}).get("url", "")
            if "docs.google.com" in url:
                return self._send(400, {"error": {"code": 400, "message": "unsupported domain"}})
            return self._new_source(path[len("/v1/"):-len("/sources")], url or "text")
        self._send(404, {})

    def _new_source(self, nb, hint, wrap=False):
        s = self.store
        s["src"] = s.get("src", 0) + 1
        name = "%s/sources/s%d" % (nb, s["src"])
        s.setdefault("sources", {})[name] = {"hint": hint, "polls": 0}
        obj = {"name": name, "state": "PROCESSING"}
        self._send(200, {"source": obj} if wrap else obj)

    def do_GET(self):
        if not self._auth():
            return
        s = self.store
        path = self.path.split("?")[0]
        if path == "/v1/notebooks":
            return self._send(200, {"notebooks": s.get("notebooks", [])})
        name = path[len("/v1/"):]
        if name in s.get("sources", {}):
            rec = s["sources"][name]
            rec["polls"] += 1
            if "blocked" in rec["hint"]:
                return self._send(200, {"name": name, "state": "FAILED",
                                        "error": {"code": 9, "message": "The source is unreachable."}})
            if "EXAMPLE-ONLY" in rec["hint"]:
                return self._send(200, {"name": name, "state": "FAILED",
                                        "error": {"code": 13, "message": "The source failed to be processed."}})
            st = "ACTIVE" if rec["polls"] >= 2 else "PROCESSING"
            return self._send(200, {"name": name, "state": st})
        self._send(404, {"error": {"message": "not found"}})


def start_server():
    Fake.store = {}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


def run_quiet(fn, *a):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(*a)
    return code, buf.getvalue()


# ---------------- source_gate ----------------
class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def gate1(self, value, kind=""):
        return sg.gate([{"value": value, "kind": kind, "title": ""}], self.tmp)[0]

    def test_01_web_ok(self):
        x = self.gate1("https://www.uspto.gov/web/offices/pac/mpep/s2141.html")
        self.assertEqual((x["kind"], x["status"]), ("web", "ok"))

    def test_02_drive_docs_fail(self):
        for u in ("https://docs.google.com/document/d/abc/edit", "https://drive.google.com/file/d/abc"):
            self.assertEqual(self.gate1(u)["status"], "fail", u)

    def test_03_http_upgraded_and_intranet_fail(self):
        x = self.gate1("http://www.wipo.int/")
        self.assertEqual(x["status"], "warn")
        self.assertTrue(x["value"].startswith("https://"))
        self.assertEqual(self.gate1("http://intranet/wiki")["status"], "fail")
        self.assertEqual(self.gate1("https://192.168.0.10/a")["status"], "fail")

    def test_04_youtube_forms(self):
        self.assertEqual(self.gate1("https://youtu.be/abcdefghijk")["kind"], "youtube")
        x = self.gate1("https://www.youtube.com/watch?v=abcdefghijk")
        self.assertEqual(len(x["warn"]), 1)  # 자막 안내만
        self.assertEqual(len(self.gate1("https://www.youtube.com/shorts/abc")["warn"]), 2)

    def test_05_patent_numbers(self):
        self.assertEqual(sg.normalize_patent("US 6,285,999 B1"), "US6285999B1")
        self.assertEqual(sg.normalize_patent("ep-1234567a1"), "EP1234567A1")
        self.assertIsNone(sg.normalize_patent("hello"))
        x = self.gate1("US6285999B1")
        self.assertEqual(x["value"], "https://patents.google.com/patent/US6285999B1/en")
        self.assertEqual(x["kind"], "web")

    def test_06_secret_text_fail(self):
        self.assertEqual(self.gate1("text: [대외비] 개량 아이디어")["status"], "fail")
        self.assertEqual(self.gate1("text: Strictly Confidential draft")["status"], "fail")
        self.assertEqual(self.gate1("text: 공개특허 3건 검토 메모")["status"], "ok")
        self.assertEqual(self.gate1("text: agenda (no NDA needed)")["status"], "fail")
        self.assertEqual(self.gate1("text: standard agenda")["status"], "ok")

    def test_07_text_limits_and_markdown(self):
        self.assertEqual(self.gate1("text: " + "가" * 400000)["status"], "fail")   # 1.2MB
        x = self.gate1("text: # 제목\n본문")
        self.assertEqual(x["mime_type"], "text/markdown")

    def test_08_files(self):
        p = os.path.join(self.tmp, "a.pdf")
        open(p, "wb").write(b"%PDF-1.4 x")
        x = self.gate1("a.pdf")
        self.assertEqual((x["status"], x["mime_type"]), ("warn", "application/pdf"))
        open(os.path.join(self.tmp, "b.hwp"), "wb").write(b"HWP")
        self.assertEqual(self.gate1("b.hwp")["mime_type"], "application/x-hwp")
        open(os.path.join(self.tmp, "c.hwpx"), "wb").write(b"x")
        self.assertIn("HWPX", self.gate1("c.hwpx")["fail"][0])
        self.assertEqual(self.gate1("none.pdf")["status"], "fail")
        open(os.path.join(self.tmp, "e.pdf"), "wb").close()
        self.assertEqual(self.gate1("e.pdf")["status"], "fail")

    def test_09_docx_secret_scan(self):
        p = os.path.join(self.tmp, "memo.docx")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("word/document.xml", "<w:document><w:t>영업비밀</w:t> 자료</w:document>")
        self.assertIn("영업비밀", self.gate1("memo.docx")["fail"][0])
        p2 = os.path.join(self.tmp, "pub.docx")
        with zipfile.ZipFile(p2, "w") as z:
            z.writestr("word/document.xml", "<w:document><w:t>공개 기준서 요약</w:t></w:document>")
        self.assertEqual(self.gate1("pub.docx")["status"], "ok")

    def test_10_duplicates_and_csv(self):
        csvp = os.path.join(self.tmp, "s.csv")
        with open(csvp, "w", encoding="utf-8") as f:
            f.write("kind,value,title\nweb,https://a.example.org/x,가\n,https://a.example.org/x/,나\n")
        items = sg.gate(sg.read_entries(csvp), self.tmp)
        self.assertEqual(items[0]["title"], "가")
        self.assertIn("중복", items[1]["fail"][0])

    def test_11_extra_keywords(self):
        x = sg.gate([{"value": "text: 프로젝트 오로라 진행", "kind": "", "title": ""}], self.tmp, ["오로라"])[0]
        self.assertEqual(x["status"], "fail")

    def test_12_example_list_exit_code(self):
        ex = os.path.join(STARTER, "examples", "sources-example.txt")
        code, out = run_quiet(sg.main, [ex])
        self.assertEqual(code, 2)
        self.assertIn("실패 6", out)


# ---------------- gn_api (모의 서버) ----------------
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.srv, self.base = start_server()
        self.tmp = tempfile.mkdtemp()
        self.logs = []
        self.cl = gn_api.Client(self.base, "T", "p1", log=self.logs.append)

    def tearDown(self):
        self.srv.shutdown()

    def plan(self):
        pdf = os.path.join(self.tmp, "공보.pdf")
        open(pdf, "wb").write(b"%PDF-1.4 demo")
        entries = [{"value": v, "kind": "", "title": ""} for v in (
            "https://www.uspto.gov/web/offices/pac/mpep/s2141.html",
            "https://blocked.example.com/paper",
            "https://docs.google.com/document/d/x/edit",     # 점검에서 빠짐
            "text: 공개 메모 # 회의",
            "공보.pdf",
        )]
        items = sg.gate(entries, self.tmp)
        p = os.path.join(self.tmp, "plan.json")
        json.dump({"items": items}, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return p

    def test_21_create_and_list(self):
        name = self.cl.create_notebook("선행조사")["name"]
        self.assertEqual(name, "notebooks/nb1")
        self.assertEqual(self.cl.list_notebooks()[0]["displayName"], "선행조사")

    def test_22_auth_headers_required(self):
        bad = gn_api.Client(self.base, "T", "", log=self.logs.append)
        with self.assertRaises(gn_api.ApiError) as cm:
            bad.create_notebook("x")
        self.assertEqual(cm.exception.status, 401)

    def test_23_workspace_hint(self):
        Fake.store["workspace"] = True
        with self.assertRaises(gn_api.ApiError) as cm:
            self.cl.list_notebooks()
        self.assertIn("Workspace", str(cm.exception))

    def test_24_add_plan_end_to_end(self):
        p = self.plan()
        out = os.path.join(self.tmp, "result.json")
        os.environ["GN_ACCESS_TOKEN"] = "T"
        code, txt = run_quiet(gn_api.main, ["--base", self.base, "--project", "p1", "add", p,
                                            "--notebook", "notebooks/nb1", "--out", out,
                                            "--interval", "0", "--poll", "0.01"])
        self.assertEqual(code, 2)  # blocked 하나 실패
        res = json.load(open(out, encoding="utf-8"))
        states = [r["state"] for r in res["results"]]
        self.assertEqual(states.count("ACTIVE"), 3)
        self.assertEqual(states.count("FAILED"), 1)
        self.assertEqual(len(res["skipped"]), 1)
        up = Fake.store["uploads"][0]
        self.assertEqual(up["ctype"], "application/pdf")
        self.assertIn("uploadType=media", up["query"])
        bodies = Fake.store["bodies"]
        self.assertTrue(any("text_content" in b for b in bodies))
        self.assertIn("열 수 없음", txt)

    def test_25_dry_run_sends_nothing(self):
        p = self.plan()
        cl = gn_api.Client(self.base, "SECRET-TOKEN", "p1", dry_run=True, log=self.logs.append)
        args = type("A", (), {"plan": p, "notebook": "notebooks/nb1", "out": None, "interval": 0,
                              "poll": 0.01, "timeout": 1})
        gn_api.cmd_add(cl, args)
        joined = "\n".join(self.logs)
        self.assertNotIn("SECRET-TOKEN", joined)
        self.assertIn("[미리보기] POST", joined)
        self.assertNotIn("bodies", Fake.store)

    def test_26_report_markdown(self):
        md = gn_api.report_md({"notebook": "notebooks/nb1", "results": [
            {"no": 1, "kind": "web", "title": "a", "state": "ACTIVE"},
            {"no": 2, "kind": "web", "title": "b", "state": "FAILED", "error": {"code": 7, "message": "paywall"}}],
            "skipped": []})
        self.assertIn("성공(ACTIVE) 1", md)
        self.assertIn("유료벽", md)


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    n = r.testsRun
    print("\n시험 %d개 — %s" % (n, "모두 통과" if r.wasSuccessful() else "실패 있음"))
    sys.exit(0 if r.wasSuccessful() else 1)
