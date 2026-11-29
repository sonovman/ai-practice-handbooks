#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""project_check.py — 바이브 코딩 프로젝트 폴더 점검 (표준 라이브러리만, 아무것도 바꾸지 않음)

안티그래비티(또는 다른 에이전트)로 앱을 만들기 전·후에 돌려 보는 점검표.
  1. 폴더 위치·이름 : 홈·바탕화면·드라이브 루트가 아닌지, 이름이 영문 소문자·숫자·하이픈인지
  2. 규칙 파일      : AGENTS.md 가 있는지(에이전트가 매번 읽는 약속)
  3. 비밀값        : .env 가 .gitignore 에 있는지, 코드에 API 키가 박혀 있지 않은지
  4. 개인정보 파일  : 이름·생년월일·연락처 같은 열이 있는 CSV가 Git에 올라갈 위치에 있지 않은지
  5. Git           : 저장소인지(되돌릴 길)

종료 코드: 0 정상 · 1 경고 · 2 실패
실행:  python tools/project_check.py            (현재 폴더)
       python tools/project_check.py C:\dev\student-records-app --report work/check.md
"""
import argparse
import csv
import os
import re
import sys

OK, WARN, FAIL = 0, 1, 2
LABEL = {OK: "정상", WARN: "경고", FAIL: "실패"}
NAME_OK = re.compile(r"^[a-z0-9]+([-_][a-z0-9]+)*$")
SKIP_DIRS = {".git", "node_modules", "dist", "build", "out", ".venv", "venv", "__pycache__", ".next"}
CODE_EXT = {".js", ".ts", ".jsx", ".tsx", ".py", ".json", ".html", ".mjs", ".cjs", ".env.example", ".md", ".yml", ".yaml", ".toml"}
KEY_PATTERNS = [
    ("OpenAI 키", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}")),
    ("Google API 키", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("Anthropic 키", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("GitHub 토큰", re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")),
]
PII_COLS = re.compile(r"(이름|성명|name|생년월일|생일|birth|주민|전화|연락처|phone|휴대|주소|address|이메일|email)", re.I)
DANGER = {"desktop", "바탕 화면", "바탕화면", "documents", "문서", "downloads", "다운로드", "system32", "windows"}


class R:
    def __init__(self):
        self.items = []

    def add(self, lv, sec, msg):
        self.items.append((lv, sec, msg))

    @property
    def code(self):
        return max([x[0] for x in self.items], default=OK)

    def text(self, root):
        out, sec = [f"# 프로젝트 점검: {root}"], None
        for lv, s, m in self.items:
            if s != sec:
                out += ["", f"## {s}"]
                sec = s
            out.append(f"- [{LABEL[lv]}] {m}")
        nf = sum(1 for x in self.items if x[0] == FAIL)
        nw = sum(1 for x in self.items if x[0] == WARN)
        out += ["", f"결과: {LABEL[self.code]} (실패 {nf} · 경고 {nw})"]
        return "\n".join(out)


def walk(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield os.path.join(base, f)


def read(p, limit=2_000_000):
    try:
        if os.path.getsize(p) > limit:
            return ""
        with open(p, "r", encoding="utf-8-sig", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def gitignored(rel, patterns):
    rel = rel.replace(os.sep, "/")
    name = rel.split("/")[-1]
    for pat in patterns:
        p = pat.strip().rstrip("/")
        if not p or p.startswith("#") or p.startswith("!"):
            continue
        p = p.lstrip("/")
        if p.endswith("*"):
            if name.startswith(p[:-1]) or rel.startswith(p[:-1]):
                return True
        if p.startswith("*."):
            if name.endswith(p[1:]):
                return True
        if rel == p or name == p or rel.startswith(p + "/"):
            return True
    return False


def check(root):
    r = R()
    root = os.path.abspath(root)
    base = os.path.basename(root)
    home = os.path.abspath(os.path.expanduser("~"))

    S = "1. 폴더 위치·이름"
    if root == home or base.lower() in DANGER or re.match(r"^[A-Za-z]:\\?$", root) or root == "/":
        r.add(FAIL, S, f"'{root}'는 전용 작업 폴더가 아님 — C:\\dev\\my-app 처럼 빈 폴더를 만들어 그 폴더를 열기")
    else:
        r.add(OK, S, f"작업 폴더: {root}")
    if NAME_OK.match(base):
        r.add(OK, S, f"폴더 이름 '{base}' — 영문 소문자·숫자·하이픈")
    else:
        why = []
        if re.search(r"[가-힣]", base):
            why.append("한글")
        if " " in base:
            why.append("띄어쓰기")
        if "." in base:
            why.append("마침표")
        if re.search(r"[A-Z]", base):
            why.append("대문자")
        r.add(WARN, S, f"폴더 이름 '{base}'에 {', '.join(why) or '특수문자'} — npm 패키지 이름·빌드 도구에서 오류가 날 수 있어 영문 소문자-하이픈 권장")
    parts = [p for p in re.split(r"[\\/]", root) if p]
    odd = [p for p in parts[:-1] if " " in p or re.search(r"[가-힣]", p)]
    if odd:
        r.add(WARN, S, f"상위 경로에 한글·띄어쓰기({odd[-1]}) — 문제가 생기면 C:\\dev 아래로 옮기기")

    S = "2. 규칙 파일"
    if os.path.isfile(os.path.join(root, "AGENTS.md")):
        n = len(read(os.path.join(root, "AGENTS.md")).splitlines())
        (r.add(WARN, S, f"AGENTS.md {n}줄 — 짧게(50줄 안쪽) 유지") if n > 120 else r.add(OK, S, f"AGENTS.md {n}줄"))
    else:
        r.add(WARN, S, "AGENTS.md 없음 — 키트의 AGENTS.md를 복사하면 에이전트가 매번 읽는 약속이 생김")

    S = "3. 비밀값"
    gi_path = os.path.join(root, ".gitignore")
    gi = read(gi_path).splitlines() if os.path.isfile(gi_path) else []
    env = os.path.join(root, ".env")
    if os.path.isfile(env) and not gitignored(".env", gi):
        r.add(FAIL, S, ".env가 .gitignore에 없음 — 깃허브에 올리면 API 키가 공개됨")
    elif gitignored(".env", gi):
        r.add(OK, S, ".gitignore에 .env 있음")
    else:
        r.add(WARN, S, ".gitignore에 .env 규칙 없음 — 미리 넣어 두기")
    found = []
    for p in walk(root):
        rel = os.path.relpath(p, root)
        name = os.path.basename(p)
        if name == ".env" or name.startswith(".env.") and name != ".env.example":
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext not in CODE_EXT and name != ".env.example":
            continue
        t = read(p)
        for label, pat in KEY_PATTERNS:
            for m in pat.finditer(t):
                low = m.group(0).lower()
                if "xxxx" in low or "example" in low or "fake" in low:  # 문서·시험용 가짜 키
                    continue
                line = t.count("\n", 0, m.start()) + 1
                found.append(f"{rel}:{line} ({label})")
    if found:
        r.add(FAIL, S, "코드에 키처럼 보이는 값: " + ", ".join(found[:5]) + " — .env로 옮기고 키는 즉시 폐기·재발급")
    else:
        r.add(OK, S, "코드에 박힌 API 키 없음")

    S = "4. 개인정보 파일"
    risky = []
    for p in walk(root):
        if not p.lower().endswith(".csv"):
            continue
        rel = os.path.relpath(p, root)
        try:
            with open(p, "r", encoding="utf-8-sig", errors="ignore") as f:
                header = next(csv.reader(f), [])
        except OSError:
            continue
        cols = [h for h in header if PII_COLS.search(h or "")]
        if cols and rel.replace(os.sep, "/").startswith(("examples/", "sample/", "samples/")):
            r.add(OK, S, f"{rel}: 예제 폴더 — 가상 데이터만 두기")
            continue
        if cols and not gitignored(rel, gi):
            risky.append(f"{rel} (열: {', '.join(cols)})")
    if risky:
        r.add(WARN, S, "개인정보 열이 있는 CSV가 Git에 올라갈 수 있음: " + "; ".join(risky[:5])
              + " — data/ 폴더로 모으고 .gitignore에 data/ 추가, 예제는 가상 데이터만")
    else:
        r.add(OK, S, "Git에 올라갈 개인정보 CSV 없음")

    S = "5. Git"
    if os.path.isdir(os.path.join(root, ".git")):
        r.add(OK, S, "Git 저장소 — 단계마다 커밋해 두면 되돌릴 수 있음")
    else:
        r.add(WARN, S, "Git 저장소가 아님 — 에이전트에게 '깃 저장소로 만들고 첫 커밋해 줘'")
    return r


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="바이브 코딩 프로젝트 점검")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    r = check(a.root)
    t = r.text(os.path.abspath(a.root))
    print(t)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(t + "\n")
    return r.code


if __name__ == "__main__":
    sys.exit(main())
