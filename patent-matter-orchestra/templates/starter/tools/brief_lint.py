# -*- coding: utf-8 -*-
"""사실 점검(요지서·검수 의견·대리인 서면 공통): 인용문 대조 · 판례 확인 상태 · 호증 존재 · 당사자 뒤바뀜
· 도면부호 · 엔지니어 답변 숫자 · 남은 빈칸.
사용: python tools/brief_lint.py work/T6/brief.md [--strict]
인용 표기: 「인용문」(을2, 7면)  — 출처 이름은 record/text/<이름>.txt 와 같게.  빈칸 표기: [확인 필요: 이유]"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (utf8, read_csv, read_json, read_text, squash, no_digits, pages, where, sentences,
                    split_bar, report, ROOT)

QUOTE = re.compile(r"「([^」]{4,})」\s*\(([^(),]+),\s*(\d+)(?:\s*[~-]\s*(\d+))?\s*면\)")
CASE = re.compile(r"(?<!\d)((?:19|20)\d{2}\s?(?:후|다|허|당|가합|나|카합|두|구합|원|정)\s?\d{2,6})(?!\d)")
EXREF = re.compile(r"(?<![가-힣])(갑|을)\s*제?\s*(\d+)\s*(?:호증)?")


def lint(text, root=ROOT, with_pos=False):
    """결과: (등급, 위치, 메시지) 목록. with_pos=True면 끝에 글자 위치를 붙인다."""
    root, out = Path(root), []

    def add(lv, pos, msg):
        out.append((lv, where(text, pos), msg, pos) if with_pos else (lv, where(text, pos), msg))

    matter = read_json(root / "case/matter.json")
    cache = {p.stem: pages(p.read_text(encoding="utf-8-sig")) for p in (root / "record/text").glob("*.txt")}
    for m in QUOTE.finditer(text):
        src = re.sub(r"\s|제|호증", "", m.group(2))
        a, b = int(m.group(3)), int(m.group(4) or m.group(3))
        head = m.group(1)[:28]
        if src not in cache:
            add("주의", m.start(), f"인용 대조 불가: record/text/{src}.txt 없음")
            continue
        body = " ".join(cache[src].get(i, "") for i in range(a, b + 1))
        parts = [x for x in re.split(r"…|\.\.\.", m.group(1)) if squash(x)]
        if all(squash(x) in squash(body) for x in parts):
            continue
        if all(no_digits(x) in no_digits(body) for x in parts):
            add("주의", m.start(), f"숫자가 다르거나 추출에서 빠짐 — 원본 PDF로 확인: {src} {a}면 「{head}」")
            continue
        other = [i for i, t in cache[src].items() if all(no_digits(x) in no_digits(t) for x in parts)]
        add("실패", m.start(), f"인용문이 {src} {a}면에 없음" + (f" (같은 문장은 {other}면)" if other else "") + f": 「{head}」")

    cites = {squash(r["case"]): r for r in read_csv(root / "case/citations.csv")}
    own = {squash(x) for x in matter.get("known_cases", [])}
    for m in CASE.finditer(text):
        k = squash(m.group(1))
        if k in own:
            continue
        if k not in cites:
            add("실패", m.start(), f"판례 목록(case/citations.csv)에 없는 사건번호: {m.group(1)}")
        elif cites[k].get("status") != "원문확인":
            add("실패", m.start(), f"원문 확인 전 판례: {m.group(1)} (상태: {cites[k].get('status') or '빈칸'})")

    idx = {re.sub(r"-.*", "", r["exhibit"]) for r in read_csv(root / "record/INDEX.csv") if r.get("exhibit")}
    if idx:
        for m in EXREF.finditer(text):
            k = m.group(1) + str(int(m.group(2)))
            if k not in idx:
                add("주의", m.start(), f"기록 목록에 없는 호증: {k}")

    us, them = matter["us"], matter["them"]
    rules = [
        (rf"(?<!피){them['role']}(?:의|이 보유한)\s*(?:\S+\s+){{0,2}}?(?:특허권|등록특허|특허발명)", f"{them['role']}에게 특허가 있는 것처럼 읽힘"),
        (rf"{us['role']}(?:의|이)\s*(?:확인대상발명|실시제품|X-\d+)", f"{us['role']}이 실시자인 것처럼 읽힘"),
        (rf"(?<!피){them['role']}\s*(?:인\s*)?{re.escape(us['short'])}", "당사자 명칭 뒤바뀜"),
        (rf"{us['role']}\s*(?:인\s*)?{re.escape(them['short'])}", "당사자 명칭 뒤바뀜"),
    ]
    for rx, why in rules:
        for m in re.finditer(rx, text):
            add("주의", m.start(), f"당사자 확인 — {why}: {m.group(0)[:40]}")
    for m in re.finditer(r"\[확인 필요[^\]]*\]|TODO|○○|△△|\?\?\?", text):
        add("실패", m.start(), f"남은 빈칸: {m.group(0)[:40]}")

    terms = {}
    for r in read_csv(root / "case/terms.csv"):
        terms.setdefault(r["name"], set()).update(split_bar(r["numeral"]))
    names = sorted(terms, key=len, reverse=True)
    if names:
        for m in re.finditer("(" + "|".join(map(re.escape, names)) + r")\s?\((\d+[a-z]?(?:,\s*\d+[a-z]?)*)\)", text):
            for n in re.split(r",\s*", m.group(2)):
                if n not in terms[m.group(1)]:
                    add("주의", m.start(), f"도면부호 확인: {m.group(0)} (목록: {', '.join(sorted(terms[m.group(1)]))})")

    for f in read_csv(root / "case/facts.csv"):
        keys, unit = split_bar(f.get("keywords")), f.get("unit", "")
        for pos, s in sentences(text):
            if keys and all(k in s for k in keys):
                for m in re.finditer(rf"(\d+(?:\.\d+)?)\s*{re.escape(unit)}", s):
                    if m.group(1) != f["value"]:
                        add("실패", pos, f"숫자 불일치 — {f['subject']}: 기준 {f['value']}{unit}({f.get('source','')}), 문서 {m.group(0)}")
    return out


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("draft")
    a.add_argument("--strict", action="store_true", help="주의도 실패로 본다")
    a.add_argument("--root", default=str(ROOT))
    n = a.parse_args()
    rows = lint(read_text(n.draft), n.root)
    code = report(rows, "사실 점검")
    return 1 if code or (n.strict and rows) else 0


if __name__ == "__main__":
    sys.exit(main())
