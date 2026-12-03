# -*- coding: utf-8 -*-
"""공통 함수 (Python 3.9+ 표준 라이브러리만)."""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = re.compile(r"=== (\d+)면 ===\n(.*?)(?=\n=== \d+면 ===|\Z)", re.S)
LOCATION = re.compile(r"\d+\s*면|\[\d{4}\]|Q-\d+(?:-\d+)?|도\s?\d+|청구항\s?\d+")
ASSERT_WORDS = ("명백히", "명백하다", "당연히", "틀림없이", "반드시 인정", "의심의 여지", "100%", "확실히")


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def read_csv(p):
    p = Path(p)
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]


def write_csv(p, rows, fields):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with Path(p).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def read_text(p):
    return Path(p).read_text(encoding="utf-8-sig")


def write_text(p, s):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(s, encoding="utf-8")


def pages(text):
    """'=== 3면 ===' 표시로 나뉜 텍스트 → {쪽: 본문}. 표시가 없으면 {1: 전체}."""
    d = {int(m.group(1)): m.group(2) for m in PAGE.finditer(text)}
    return d or {1: text}


def page_at(text, pos):
    """글자 위치가 몇 면인지. 표시가 없으면 None."""
    found = None
    for m in re.finditer(r"=== (\d+)면 ===", text[:pos]):
        found = int(m.group(1))
    return found


def line_at(text, pos):
    return text.count("\n", 0, pos) + 1


def where(text, pos):
    p = page_at(text, pos)
    return f"{p}면" if p else f"{line_at(text, pos)}행"


def sentences(text):
    """(시작 위치, 문장) 목록. 마침표·물음표·줄바꿈 기준."""
    out, start = [], 0
    for m in re.finditer(r"[.?!。]\s|\n", text + "\n"):
        s = text[start:m.end()].strip()
        if s:
            out.append((start + (len(text[start:m.end()]) - len(text[start:m.end()].lstrip())), s))
        start = m.end()
    return out


def squash(s):
    """비교용: 공백과 문장부호를 지운다. 숫자·한글·영문·원문자는 남긴다."""
    return re.sub(r"[^0-9A-Za-z가-힣㉠-㉭①-⑳]", "", s)


def no_digits(s):
    return re.sub(r"[0-9]", "", squash(s))


def split_bar(s):
    return [x.strip() for x in (s or "").split("|") if x.strip()]


def report(rows, title="판정"):
    """rows: (등급, 위치, 메시지). 실패가 있으면 1을 돌려준다."""
    order = {"실패": 0, "주의": 1, "통과": 2}
    for lv, loc, msg in sorted(rows, key=lambda r: (order.get(r[0], 3), str(r[1]))):
        print(f"[{lv}] {loc}: {msg}" if loc else f"[{lv}] {msg}")
    f = sum(r[0] == "실패" for r in rows)
    w = sum(r[0] == "주의" for r in rows)
    print(f"\n{title}: {'실패' if f else '경고' if w else '통과'} (실패 {f}, 주의 {w})")
    return 1 if f else 0
