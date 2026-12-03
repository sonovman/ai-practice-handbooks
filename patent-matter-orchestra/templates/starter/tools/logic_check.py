# -*- coding: utf-8 -*-
"""S7 논리 점검: 쟁점 블록마다 결론·주장·근거·불리한 자료·예상 반박·답이 있는지, 근거에 원문 위치가 있는지,
결론이 단정인지, 주장과 근거가 같은 말인지(순환), 살리기로 한 쟁점이 빠졌는지, '추정' 답변에 기대는지.
사용: python tools/logic_check.py work/T6/brief.md [--require 주장]
블록 형식:
### I-02 제목
- 결론: (가능성 표현)
- 주장:
- 근거: 「…」(청구서, 4면) · Q-02-1
- 불리한 자료:
- 예상 반박:
- 답:"""
import argparse, re, sys
from difflib import SequenceMatcher
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_csv, read_text, report, LOCATION, ASSERT_WORDS, ROOT

FIELDS = ("결론", "주장", "근거", "불리한 자료", "예상 반박", "답")
POSSIBLE = ("여지", "가능성", "볼 수 있", "보인다", "판단될", "타당", "어렵다", "크다", "높다", "낮다", "볼 것")


def blocks(text):
    for m in re.finditer(r"^###\s+(I-\d+)\s*(.*?)\n(.*?)(?=^#{1,3}\s|\Z)", text, re.S | re.M):
        body, f = m.group(3), {}
        for k in FIELDS:
            x = re.search(rf"^-\s*{k}\s*:\s*(.*?)(?=^-\s*(?:{'|'.join(FIELDS)})\s*:|\Z)", body, re.S | re.M)
            f[k] = " ".join(x.group(1).split()) if x else None
        yield m.group(1), m.group(2).strip(), f, text.count("\n", 0, m.start()) + 1


def check(text, issues, answers, require="주장"):
    res, seen = [], set()
    est = {a["q_id"] for a in answers if a.get("confidence") in ("추정", "모름")}
    known = {r["id"]: r for r in issues}
    for iid, title, f, ln in blocks(text):
        loc = f"{iid} ({ln}행)"
        seen.add(iid)
        if iid not in known:
            res.append(("주의", loc, "쟁점표에 없는 쟁점 번호"))
        for k in FIELDS:
            if not f[k]:
                res.append(("실패" if k in ("결론", "주장", "근거") else "주의", loc, f"'{k}' 칸이 없거나 비어 있음"))
        if f["근거"] and not LOCATION.search(f["근거"]):
            res.append(("실패", loc, "근거에 원문 위치(면·[문단]·도·Q-번호)가 없음"))
        if f["결론"]:
            hit = [w for w in ASSERT_WORDS if w in f["결론"]]
            if hit:
                res.append(("주의", loc, f"결론이 단정적: {', '.join(hit)}"))
            elif not any(w in f["결론"] for w in POSSIBLE):
                res.append(("주의", loc, "결론에 가능성 표현이 없음(예: '~로 볼 여지가 크다')"))
        if f["주장"] and f["근거"] and SequenceMatcher(None, f["주장"], f["근거"]).ratio() > 0.75:
            res.append(("실패", loc, "근거가 주장을 되풀이함(순환 논증)"))
        if f["예상 반박"] and not f["답"]:
            res.append(("실패", loc, "예상 반박에 대한 답이 없음"))
        if f["불리한 자료"] and re.fullmatch(r"(없음|없다|-|해당 없음)\.?", f["불리한 자료"]):
            res.append(("주의", loc, "불리한 자료 '없음' — 정말 찾아봤는지 확인(찾은 범위를 적기)"))
        for q in re.findall(r"Q-\d+(?:-\d+)?", " ".join(v or "" for v in f.values())):
            if q in est:
                res.append(("주의", loc, f"{q}는 '추정' 답변 — 사실 확인 전에는 주장의 근거로 쓰지 않기"))
    for iid, r in known.items():
        if r.get("decision") == require and iid not in seen:
            res.append(("실패", iid, f"'{require}'로 정한 쟁점이 문서에 없음"))
    return res


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("doc")
    a.add_argument("--require", default="주장", help="issues.csv decision 칸에서 반드시 다뤄야 할 값")
    n = a.parse_args()
    res = check(read_text(n.doc), read_csv(ROOT / "case/issues.csv"), read_csv(ROOT / "case/answers.csv"), n.require)
    return report(res, "논리 점검")


if __name__ == "__main__":
    sys.exit(main())
