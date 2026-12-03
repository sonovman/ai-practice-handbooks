# -*- coding: utf-8 -*-
"""S1 청구항 구성요소 분해 + 도면 부호·명세서 문단 대응 + 선행 기재(상기) 점검.
사용: python tools/claim_split.py record/text/특허공보.txt --claim 1 [--out work/T1] [--write-terms]
결과: <out>/elements.csv, <out>/elements.md  (해석·질문 칸은 사람·AI가 채운다)"""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_text, write_csv, write_text, report, ROOT

NUM = re.compile(r"([가-힣A-Za-z][가-힣A-Za-z ]{0,14}?)\s?\((\d+[a-z]?)\)")


def claim_text(text, no):
    m = re.search(rf"\[청구항\s*{no}\]\s*(.*?)(?=\n\[청구항|\n=== |\n부호의 설명|\Z)", text, re.S)
    if not m:
        raise SystemExit(f"청구항 {no}을 찾지 못했습니다. '[청구항 {no}]' 표시를 확인하세요.")
    return " ".join(m.group(1).split())


def split_claim(claim):
    """세미콜론으로 나누고, 마지막 덩어리에서 '포함하고,' 뒤의 특징부와 말미의 발명 대상을 떼어 낸다."""
    parts = [p.strip() for p in claim.split(";") if p.strip()]
    last = re.sub(r"^및\s*", "", parts[-1])
    feature, subject = "", ""
    m = re.search(r"^(.*?)(?:를|을)\s*포함(?:하고|하며|하되)\s*,?\s*(.*)$", last)
    if m:
        last, rest = m.group(1).strip(), m.group(2).strip()
        s = re.search(r"^(.*?)(?:것을\s*특징으로\s*하는|하는)\s+(.+?)\.?$", rest)
        feature, subject = (s.group(1).strip(), s.group(2).strip()) if s else (rest, "")
    else:
        s = re.search(r"^(.*?)(?:를|을)\s*포함하는\s+(.+?)\.?$", last)
        if s:
            last, subject = s.group(1).strip(), s.group(2).strip()
    body = parts[:-1] + [last]
    letters = "ABCDEFGHIJKLMNOP"
    els = [{"id": f"1{letters[i]}", "kind": "구성", "text": t} for i, t in enumerate(body)]
    if feature:
        els.append({"id": f"1{letters[len(body)]}", "kind": "특징부", "text": feature})
    return els, subject


def legend(text):
    m = re.search(r"부호의 설명\s*\n(.*?)(?:\n도\s?\d|\n=== |\Z)", text, re.S)
    if not m:
        return {}
    return {n: name.strip() for n, name in re.findall(r"(\d+[a-z]?)\s*:\s*([^\d:]+?)(?=\s+\d+[a-z]?\s*:|\s*$)", m.group(1))}


def paragraphs(text):
    return re.findall(r"\[(\d{4})\]\s*([^\n]*)", text)


def figures(text):
    return re.findall(r"(도\s?\d+)\s*[은는]\s*([^,.\n]*)", text)


def analyse(text, no):
    claim = claim_text(text, no)
    els, subject = split_claim(claim)
    leg = legend(text)
    paras = paragraphs(text)
    figs = figures(text)
    issues, introduced = [], []
    for e in els:
        pairs = [(n.strip(), d) for n, d in NUM.findall(e["text"])]
        names = []
        for name, num in pairs:
            name = re.sub(r"^(상기|및|그|이)\s*", "", name).strip()
            names.append(f"{name}({num})")
            if leg and num not in leg:
                issues.append(("주의", e["id"], f"부호 {num}이 부호의 설명에 없음"))
            elif leg and squash_name(leg[num]) not in squash_name(name):
                issues.append(("실패", e["id"], f"'{name}({num})' — 부호의 설명은 {num}: {leg[num]}"))
        for ante in re.findall(r"상기\s+([가-힣A-Za-z ]{1,12}?)\s?\(", e["text"]):
            if not any(squash_name(ante) in squash_name(x) for x in introduced):
                issues.append(("실패", e["id"], f"선행 기재 없음: '상기 {ante.strip()}'"))
        introduced += [re.sub(r"\(.*", "", x) for x in names]
        nums = sorted({n for _, n in pairs}, key=lambda x: int(re.sub(r"\D", "", x)))
        e["numerals"] = "|".join(nums)
        e["terms"] = "|".join(dict.fromkeys(names))
        main = (pairs[0][1] if e["kind"] == "특징부" else pairs[-1][1]) if pairs else ""
        e["primary"] = main
        e["paragraphs"] = "|".join(f"[{p}]" for p, body in paras if main and f"({main})" in body)
        e["figures"] = "|".join(f.replace(" ", "") for f, body in figs if main and (f"({main})" in body or leg.get(main, "@@") in body))
        e["meaning"] = ""
        e["question"] = ""
        if not e["paragraphs"]:
            issues.append(("주의", e["id"], "이 구성의 부호가 나오는 명세서 문단을 찾지 못함 — 직접 확인"))
    return claim, els, subject, leg, issues


def squash_name(s):
    return re.sub(r"\s", "", s)


def c(v):
    return v.replace("|", ", ") if v else "-"


def to_md(no, claim, els, subject, leg):
    rows = "\n".join(
        f"| {e['id']} | {e['kind']} | {e['text']} | {c(e['numerals'])} | {c(e['paragraphs'])} | {c(e['figures'])} | | |"
        for e in els)
    lg = ", ".join(f"{k}: {v}" for k, v in leg.items()) or "(부호의 설명 없음)"
    return (f"# 청구항 {no} 구성요소 분해표\n\n- 발명의 대상: {subject or '(찾지 못함)'}\n- 부호: {lg}\n\n"
            f"| 구성 | 종류 | 청구항 문언 | 부호 | 명세서 문단 | 도면 | 의미(구조·성질·작동·원리) | 확인할 점 |\n"
            f"|---|---|---|---|---|---|---|---|\n{rows}\n\n"
            "> 의미 칸은 문언 → 명세서 문단 → 도면 순서로 채우고, 문단번호를 붙인다. 추측은 '[가설]'로 표시한다.\n")


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("source")
    a.add_argument("--claim", default="1")
    a.add_argument("--out", default=str(ROOT / "work/T1"))
    a.add_argument("--write-terms", action="store_true", help="case/terms.csv를 부호의 설명으로 새로 쓴다")
    n = a.parse_args()
    text = read_text(n.source)
    claim, els, subject, leg, issues = analyse(text, n.claim)
    out = Path(n.out)
    write_csv(out / "elements.csv", els, ["id", "kind", "text", "primary", "numerals", "terms", "paragraphs", "figures", "meaning", "question"])
    write_text(out / "elements.md", to_md(n.claim, claim, els, subject, leg))
    if n.write_terms and leg:
        write_csv(ROOT / "case/terms.csv", [{"name": v, "numeral": k} for k, v in leg.items()], ["name", "numeral"])
    print(f"구성 {len(els)}개 → {out / 'elements.md'}")
    for e in els:
        print(f"  {e['id']} ({e['kind']}) 중심 부호 {e['primary'] or '-'} · 부호 {e['numerals'] or '-'} · 문단 {e['paragraphs'] or '-'} · 도면 {e['figures'] or '-'}")
    return report(issues, "분해 점검")


if __name__ == "__main__":
    sys.exit(main())
