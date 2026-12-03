# -*- coding: utf-8 -*-
"""S6 대리인 서면 검수: PDF에서 뽑은 텍스트(record/text/<이름>.txt, '=== N면 ===' 표시)를 사실 점검하고,
요지서에서 살리기로 한 쟁점이 빠졌는지, 단정 표현이 있는지 본 뒤 '검수 의견표'를 만든다.
PDF 자체에 메모를 달지 않고, 면수를 붙인 별도 의견표(수정안·이유·근거 칸)로 대리인에게 회신한다.
사용: python tools/review_draft.py record/text/대리인초안.txt [--out work/T8/review.md] [--decisions 주장,예비주장]"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_csv, read_text, write_text, where, sentences, split_bar, report, ASSERT_WORDS, ROOT
from brief_lint import lint


def excerpt(text, pos, n=46):
    line = text[pos:].split("\n", 1)[0].strip()
    return (line[:n] + "…") if len(line) > n else line


def review(text, issues, decisions=("주장", "예비주장"), root=ROOT):
    rows = []
    for lv, loc, msg, pos in lint(text, root, with_pos=True):
        kind = ("인용" if "인용" in msg else "판례" if "판례" in msg or "사건번호" in msg else "숫자" if "숫자" in msg
                else "당사자" if "당사자" in msg else "부호" if "부호" in msg else "빈칸" if "빈칸" in msg else "사실")
        rows.append((lv, loc, kind, excerpt(text, pos), msg))
    for pos, s in sentences(text):
        hit = [w for w in ASSERT_WORDS if w in s]
        if hit:
            rows.append(("주의", where(text, pos), "표현", s[:46], f"단정 표현({', '.join(hit)}) — 근거의 강도에 맞게 낮추기"))
    for r in issues:
        if r.get("decision") in decisions:
            keys = split_bar(r.get("keywords"))
            if keys and not any(k in text for k in keys):
                rows.append(("실패", "-", "누락", r["id"], f"요지서에서 '{r['decision']}'으로 정한 쟁점이 서면에 없음: {r['issue'][:40]}"))
    return rows


def to_md(rows, src):
    out = [f"# 검수 의견표 — {src}\n",
           "대리인께: 아래는 사내 검토 의견입니다. 수정안 칸은 제안이며, 최종 문안은 대리인께서 판단해 주십시오.\n",
           "| 번호 | 위치 | 유형 | 서면 발췌 | 검토 의견 | 수정안 | 근거 |", "|---|---|---|---|---|---|---|"]
    order = {"실패": 0, "주의": 1}
    for i, (lv, loc, kind, ex, msg) in enumerate(sorted(rows, key=lambda r: (order.get(r[0], 2), r[1])), 1):
        out.append(f"| {i} | {loc} | {kind}({lv}) | {ex.replace('|', '/')} | {msg.replace('|', '/')} |  |  |")
    out.append("\n> 도구가 못 보는 것: 논리의 흐름, 유불리, 전략, 표현의 설득력 — 사람이 읽고 의견을 더한다.\n")
    return "\n".join(out)


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("draft_text")
    a.add_argument("--out", default=str(ROOT / "work/T8/review.md"))
    a.add_argument("--decisions", default="주장,예비주장")
    n = a.parse_args()
    text = read_text(n.draft_text)
    if "=== " not in text:
        print("[주의] 면 표시(=== N면 ===)가 없습니다. extract_text.py로 PDF를 다시 뽑으면 위치가 면수로 나옵니다.")
    rows = review(text, read_csv(ROOT / "case/issues.csv"), tuple(n.decisions.split(",")))
    write_text(n.out, to_md(rows, Path(n.draft_text).name))
    print(f"의견 {len(rows)}건 → {n.out}")
    return report([(r[0], r[1], f"[{r[2]}] {r[4]}") for r in rows], "검수 점검")


if __name__ == "__main__":
    sys.exit(main())
