# -*- coding: utf-8 -*-
"""배포본·예시·시험 데이터의 비식별화 점검.

  python tools/deid_scan.py <폴더나 ZIP> [--deny 금지어.txt] [--report 결과.md]

찾는 것(파일 내용과 파일·폴더 이름 모두)
  실패: 특허·출원번호 모양, 심판·법원 사건번호 모양, 사용자 이름이 든 절대경로, 이메일, 전화번호,
        --deny 파일의 금지어(실제 사건명·회사명·제품명 등 — 이 파일은 배포본에 넣지 않는다)
  주의: 실제 날짜 모양(YYYY-MM-DD) — 문서 작성일 등 의도한 것인지 사람이 확인
허용: DEMO- 로 시작하는 합성 식별자, '합성 시험값' 표시가 있는 줄,
      config/public-precedents.txt에 사람이 올린 공개 판례 번호(그 번호만 — 다른 사건번호는 그대로 실패).
보고에는 파일·줄·유형만 적고, 찾은 값은 다시 적지 않는다.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FAIL, PKG, PASS, WARN, report, utf8, worst

TEXT = {".md", ".txt", ".csv", ".json", ".py", ".html", ".css", ".js", ".yaml", ".yml", ".toml", ""}
PATTERNS = [
    (FAIL, "특허·출원번호 모양", re.compile(r"\b(10|20|30|40)-\d{4}-\d{7}\b|\b10-\d{7}\b|\b(US|EP|KR|JP|CN)\s?\d{7,}\b")),
    (FAIL, "심판 사건번호 모양", re.compile(r"\b\d{4}\s?(당|원|허|후|정|헌)\s?\d{1,6}\b")),
    (FAIL, "법원 사건번호 모양", re.compile(r"\b\d{4}\s?(가합|가단|나|다|카합|고합|노|도|누|구합)\s?\d{1,6}\b")),
    (FAIL, "사용자 절대경로", re.compile(r"[A-Za-z]:\\+Users\\+[^\\\s]+|/Users/[^/\s]+|/home/[a-z][^/\s]*", re.I)),
    (FAIL, "이메일", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    (FAIL, "전화번호", re.compile(r"\b0\d{1,2}-\d{3,4}-\d{4}\b")),
    (WARN, "실제 날짜 모양", re.compile(r"\b(19|20)\d{2}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b")),
]
SKIP_LINE = "합성 시험값"
ALLOW = re.compile(r"\bDEMO-[A-Z0-9-]+")
SELF = {"deid_scan.py", "test_tools.py"}       # 정규식·합성 시험값을 담은 파일 자체
PRECEDENTS = PKG / "config" / "public-precedents.txt"


def public_precedents(path=PRECEDENTS):
    p = Path(path)
    if not p.is_file():
        return []
    return [x.strip() for x in p.read_text(encoding="utf-8-sig").splitlines() if x.strip() and not x.startswith("#")]


def _files(target):
    t = Path(target)
    if t.is_file() and t.suffix == ".zip":
        with zipfile.ZipFile(t) as z:
            for n in z.namelist():
                if not n.endswith("/"):
                    yield n, (z.read(n).decode("utf-8", "ignore") if Path(n).suffix.lower() in TEXT else None)
    else:
        for p in sorted(t.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                rel = p.relative_to(t).as_posix()
                yield rel, (p.read_text(encoding="utf-8", errors="ignore") if p.suffix.lower() in TEXT else None)


def scan(target, deny=(), allow=None):
    res = []
    deny = [d for d in deny if d.strip()]
    allow = public_precedents() if allow is None else list(allow)
    for rel, text in _files(target):
        name = Path(rel).name
        for lvl, kind, rx in PATTERNS:
            if rx.search(ALLOW.sub("", rel)):
                res.append((lvl, rel, "파일·폴더 이름: " + kind))
        if any(d in rel for d in deny):
            res.append((FAIL, rel, "파일·폴더 이름: 금지어"))
        if text is None or name in SELF:
            continue
        for i, ln in enumerate(text.splitlines(), 1):
            if SKIP_LINE in ln:
                continue
            s = ALLOW.sub("", ln)
            for x in allow:
                s = re.sub(r"(?<![0-9]){}(?![0-9])".format(re.escape(x)), "", s)
            for lvl, kind, rx in PATTERNS:
                if rx.search(s):
                    res.append((lvl, rel, "{}줄: {}".format(i, kind)))
            if any(d in ln for d in deny):
                res.append((FAIL, rel, "{}줄: 금지어".format(i)))
    if not res:
        res.append((PASS, str(Path(target).name), "식별정보 후보 없음"))
    return res


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="비식별화 점검")
    ap.add_argument("target")
    ap.add_argument("--deny")
    ap.add_argument("--report")
    ap.add_argument("--fail-on-warn", action="store_true")
    a = ap.parse_args(argv)
    deny = Path(a.deny).read_text(encoding="utf-8-sig").splitlines() if a.deny else []
    res = scan(a.target, deny)
    sys.stdout.write(report("비식별화 점검", res, a.report))
    w = worst(res)
    return 1 if w == FAIL or (a.fail_on_warn and w == WARN) else 0


if __name__ == "__main__":
    sys.exit(main())
