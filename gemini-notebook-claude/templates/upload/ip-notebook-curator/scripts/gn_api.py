#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gn_api.py — Google 공식 Gemini Notebook API(notebook.googleapis.com) 직접 호출 (표준 라이브러리만)

중계 서버 없이 내 PC에서 Google 주소로만 요청합니다. MCP 커넥터로는 안 되는
'파일 업로드(PDF·HWP·DOCX 등)'도 공식 REST 업로드로 처리합니다.

준비 (한 번)
  1) Google Cloud 프로젝트에서 Gemini Notebook API 사용 설정
  2) gcloud 설치 후:
     gcloud auth application-default login --scopes="https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/notebook"
  3) 환경 변수 GN_PROJECT=프로젝트ID  (토큰은 gcloud에서 자동으로 받음, 1시간마다 만료)
     직접 넣으려면 GN_ACCESS_TOKEN=토큰  (설정 파일·코드에 적지 말 것)

명령
  python tools/gn_api.py list
  python tools/gn_api.py create "선행조사-전고체전지"
  python tools/gn_api.py add work/plan.json --notebook notebooks/XXXX --out work/result.json
  python tools/gn_api.py add work/plan.json --notebook notebooks/XXXX --dry-run   (보낼 내용만 보기)
  python tools/gn_api.py sources --notebook notebooks/XXXX
  python tools/gn_api.py report work/result.json --md work/result.md

주의: 개인 Google 계정만 됩니다(공개 미리보기 기간, Workspace 계정은 403). 삭제 기능은 API에 없습니다.
"""
import argparse
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://notebook.googleapis.com"
CREATE_INTERVAL = 3.1          # 1인당 소스 추가 분당 20회 → 3초 남짓 간격

ERROR_KO = {
    3: "형식·길이 문제(너무 김·빈 소스·차단 도메인·안전 차단)",
    7: "접근 거부(유료벽·로그인 필요)",
    8: "소스 한도 초과",
    9: "열 수 없음(자동 접근 차단·주소 오류)",
    13: "처리 실패(유튜브 자막 없음 등 내부 처리 오류)",
}
HTTP_HINT = {
    400: "요청 형식 오류 — Drive/Docs 주소, 지원 안 되는 형식, 빈 텍스트인지 확인",
    401: "토큰 만료 또는 범위(scope) 누락 — gcloud 로그인을 notebook 범위로 다시",
    403: "권한 없음 — Workspace(회사·학교) 계정이거나, x-goog-user-project 누락, 노트북 접근 권한 없음",
    404: "없음 — 노트북 이름 오류이거나, 이 계정으로 notebook.google.com에 한 번도 들어가지 않음",
    429: "한도 초과 — 잠시 뒤 다시(분당 요청 한도)",
}


class ApiError(Exception):
    def __init__(self, status, body):
        self.status, self.body = status, body
        hint = HTTP_HINT.get(status, "")
        if "WORKSPACE_ACCOUNT_NOT_SUPPORTED" in body:
            hint = "Workspace(회사·학교) 계정은 공개 미리보기 기간에 지원되지 않습니다. 개인 Google 계정으로."
        if "Account not found" in body:
            hint = "이 계정으로 notebook.google.com에 한 번 접속한 뒤 다시 하세요."
        super().__init__("HTTP %d: %s %s" % (status, hint, body[:300]))


def get_token():
    tok = os.environ.get("GN_ACCESS_TOKEN", "").strip()
    if tok:
        return tok
    gc = shutil.which("gcloud") or shutil.which("gcloud.cmd")
    if not gc:
        raise SystemExit("토큰이 없습니다. gcloud를 설치하고 application-default login을 하거나 GN_ACCESS_TOKEN을 설정하세요.")
    out = subprocess.run([gc, "auth", "application-default", "print-access-token"],
                         capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip():
        raise SystemExit("gcloud 토큰 발급 실패: " + out.stderr.strip()[:300])
    return out.stdout.strip()


class Client:
    def __init__(self, base, token, project, dry_run=False, log=print):
        self.base, self.token, self.project = base.rstrip("/"), token, project
        self.dry_run, self.log = dry_run, log

    def _headers(self, ctype="application/json"):
        h = {"Authorization": "Bearer " + self.token, "Content-Type": ctype}
        if self.project:
            h["x-goog-user-project"] = self.project
        return h

    def call(self, method, path, body=None, raw=None, ctype="application/json", retry=1):
        url = self.base + path
        data = raw if raw is not None else (json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None)
        if self.dry_run:
            shown = "(파일 %d바이트)" % len(raw) if raw is not None else json.dumps(body, ensure_ascii=False)[:400]
            self.log("[미리보기] %s %s  헤더: Authorization: Bearer ****, x-goog-user-project: %s\n           본문: %s"
                     % (method, url, self.project or "(없음)", shown))
            return {"name": "(dry-run)", "state": "DRY_RUN"}
        req = urllib.request.Request(url, data=data, method=method, headers=self._headers(ctype))
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read().decode("utf-8")
                return json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            body_txt = e.read().decode("utf-8", "ignore")
            if e.code == 429 and retry > 0:
                wait = float(os.environ.get("GN_RETRY_WAIT", "20"))
                self.log("  한도 초과(429) — %.0f초 쉬고 한 번 더 시도" % wait)
                time.sleep(wait)
                return self.call(method, path, body, raw, ctype, retry - 1)
            raise ApiError(e.code, body_txt)

    # --- 노트북 ---
    def list_notebooks(self):
        res, token = [], ""
        while True:
            q = "?pageSize=100" + ("&pageToken=" + urllib.parse.quote(token) if token else "")
            r = self.call("GET", "/v1/notebooks" + q)
            res += r.get("notebooks", [])
            token = r.get("nextPageToken", "")
            if not token or self.dry_run:
                return res

    def create_notebook(self, title):
        return self.call("POST", "/v1/notebooks", {"display_name": title})

    def list_sources(self, nb):
        return self.call("GET", "/v1/%s/sources?pageSize=100" % nb).get("sources", [])

    # --- 소스 ---
    def add_item(self, nb, item):
        kind = item["kind"]
        if kind in ("web", "youtube"):
            body = {"web_content": {"url": item["value"]}}
            if kind == "web" and item.get("title"):
                body["display_name"] = item["title"]
            return self.call("POST", "/v1/%s/sources" % nb, body)
        if kind == "text":
            body = {"display_name": item.get("title") or "텍스트",
                    "mime_type": item.get("mime_type", "text/plain"),
                    "text_content": {"content": item["value"]}}
            return self.call("POST", "/v1/%s/sources" % nb, body)
        if kind == "file":
            path = item["value"]
            mime = item.get("mime_type") or mimetypes.guess_type(path)[0] or "application/octet-stream"
            name = item.get("title") or os.path.basename(path)
            q = "?uploadType=media&source.displayName=" + urllib.parse.quote(name)
            with open(path, "rb") as f:
                raw = f.read()
            return self.call("POST", "/upload/v1/%s/sources:upload%s" % (nb, q), raw=raw, ctype=mime)
        raise ValueError("알 수 없는 종류: " + kind)

    def wait_source(self, name, timeout=300, interval=2.0):
        t0 = time.time()
        while True:
            r = self.call("GET", "/v1/" + name)
            st = r.get("state", "")
            if st in ("ACTIVE", "FAILED") or time.time() - t0 > timeout:
                return r
            time.sleep(interval)


def source_name(resp):
    """응답에서 소스 이름 찾기 (소스 자체 또는 업로드 응답의 source 필드)."""
    if "source" in resp and isinstance(resp["source"], dict):
        return resp["source"].get("name", "")
    return resp.get("name", "")


def cmd_add(cl, a):
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    items = [x for x in plan.get("items", []) if x.get("action") == "add"]
    skipped = [x for x in plan.get("items", []) if x.get("action") != "add"]
    if not a.notebook.startswith("notebooks/"):
        raise SystemExit("--notebook 은 notebooks/로 시작하는 이름이어야 합니다(list·create 결과의 name).")
    results = []
    interval = CREATE_INTERVAL if a.interval is None else a.interval
    for i, it in enumerate(items):
        if i and not cl.dry_run:
            time.sleep(interval)
        label = it.get("title") or it["value"][:60]
        try:
            resp = cl.add_item(a.notebook, it)
            name = source_name(resp)
            rec = {"no": it.get("no"), "kind": it["kind"], "title": label, "input": it.get("input"), "name": name,
                   "state": resp.get("state") or (resp.get("source") or {}).get("state", "")}
            cl.log("  등록 요청: %s → %s" % (label, name or "-"))
        except ApiError as e:
            rec = {"no": it.get("no"), "kind": it["kind"], "title": label, "input": it.get("input"),
                   "state": "REJECTED", "http": e.status, "message": str(e)}
            cl.log("  거절: %s — %s" % (label, e))
        results.append(rec)
    if not cl.dry_run:
        for rec in results:
            if rec.get("name") and rec.get("state") not in ("ACTIVE", "FAILED", "REJECTED"):
                r = cl.wait_source(rec["name"], timeout=a.timeout, interval=a.poll)
                rec["state"] = r.get("state", "UNKNOWN")
                if r.get("error"):
                    rec["error"] = r["error"]
    out = {"notebook": a.notebook, "results": results,
           "skipped": [{"no": x.get("no"), "input": x.get("input"), "why": x.get("fail")} for x in skipped]}
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
    cl.log(report_md(out))
    return 2 if any(r["state"] in ("FAILED", "REJECTED") for r in results) else 0


def report_md(data):
    rs = data.get("results", [])
    ok = sum(1 for r in rs if r.get("state") == "ACTIVE")
    bad = [r for r in rs if r.get("state") in ("FAILED", "REJECTED")]
    lines = ["# 소스 등록 결과", "", "- 노트북: `%s`" % data.get("notebook", ""),
             "- 요청 %d · 성공(ACTIVE) %d · 실패 %d · 점검에서 뺀 항목 %d"
             % (len(rs), ok, len(bad), len(data.get("skipped", []))), "",
             "| # | 결과 | 종류 | 제목 | 사유 |", "|---|---|---|---|---|"]
    for r in rs:
        why = ""
        if r.get("error"):
            code = r["error"].get("code")
            why = "%s (%s)" % (ERROR_KO.get(code, "기타"), r["error"].get("message", ""))
        elif r.get("message"):
            why = r["message"][:120]
        state = {"ACTIVE": "성공", "FAILED": "**실패**", "REJECTED": "**거절**"}.get(r.get("state"), r.get("state", ""))
        lines.append("| %s | %s | %s | %s | %s |" % (r.get("no", ""), state, r.get("kind", ""),
                                                   str(r.get("title", "")).replace("|", "/"), why.replace("|", "/")))
    if bad:
        lines += ["", "실패·거절 소스는 API로 지울 수 없습니다. Gemini Notebook 화면에서 정리하세요(실패한 소스 일괄 제거 메뉴)."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gemini Notebook 공식 API 직접 호출")
    ap.add_argument("--base", default=os.environ.get("GN_BASE", DEFAULT_BASE), help=argparse.SUPPRESS)
    ap.add_argument("--project", default=os.environ.get("GN_PROJECT", ""), help="Google Cloud 프로젝트 ID")
    ap.add_argument("--dry-run", action="store_true", help="요청을 보내지 않고 보낼 내용만 출력")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="노트북 목록")
    c = sub.add_parser("create", help="노트북 만들기")
    c.add_argument("title")
    s = sub.add_parser("sources", help="노트북의 소스 목록과 상태")
    s.add_argument("--notebook", required=True)
    d = sub.add_parser("add", help="source_gate 계획(JSON)대로 소스 등록 후 상태 확인")
    d.add_argument("plan")
    d.add_argument("--notebook", required=True)
    d.add_argument("--out")
    d.add_argument("--interval", type=float, default=None, help=argparse.SUPPRESS)
    d.add_argument("--poll", type=float, default=2.0, help=argparse.SUPPRESS)
    d.add_argument("--timeout", type=float, default=300)
    r = sub.add_parser("report", help="등록 결과 JSON을 표로")
    r.add_argument("result")
    r.add_argument("--md")
    a = ap.parse_args(argv)

    if a.cmd == "report":
        with open(a.result, encoding="utf-8") as f:
            md = report_md(json.load(f))
        if a.md:
            with open(a.md, "w", encoding="utf-8") as f:
                f.write(md)
        print(md)
        return 0

    token = "DRY-RUN" if a.dry_run else get_token()
    if not a.project and not a.dry_run:
        print("경고: GN_PROJECT(프로젝트 ID)가 없습니다. gcloud ADC 토큰은 x-goog-user-project 헤더가 필요합니다.", file=sys.stderr)
    cl = Client(a.base, token, a.project, dry_run=a.dry_run)
    try:
        if a.cmd == "list":
            for nb in cl.list_notebooks():
                print("%s\t%s" % (nb.get("name", ""), nb.get("displayName") or nb.get("display_name", "")))
        elif a.cmd == "create":
            nb = cl.create_notebook(a.title)
            print(nb.get("name", ""))
        elif a.cmd == "sources":
            for s_ in cl.list_sources(a.notebook):
                print("%s\t%s\t%s" % (s_.get("state", ""), s_.get("displayName") or s_.get("display_name", ""), s_.get("name", "")))
        elif a.cmd == "add":
            return cmd_add(cl, a)
    except ApiError as e:
        print("오류: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
