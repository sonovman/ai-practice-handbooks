#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claims_to_ledger.py — 청구항을 '원자적 한정 원장(Limitation Ledger)' 표로 분해 (표준 라이브러리만 사용)

사용법:
    python tools/claims_to_ledger.py work/명세서초안.md -o work/한정원장.md

청구항을 세미콜론(;)과 줄 단위로 나누어 한정(limitation) 후보를 만들고,
유형(구조/단계/조건/기능)을 추정해 원장 골격을 생성한다.
'상세설명·도면 근거'와 '회피 가능성' 열은 에이전트와의 대화로 채운다.
"""
import argparse
import re
import sys
import unicodedata


def _norm(s):
    return unicodedata.normalize("NFC", s)


def parse_claims(text):
    text = _norm(text)
    zone_m = re.search(r"【(?:특허)?청구범위】", text)
    zone = text[zone_m.start():] if zone_m else text
    end_m = re.search(r"【요약서?】", zone)
    if end_m:
        zone = zone[: end_m.start()]
    pat = re.compile(r"【청구항\s*(\d+)】")
    marks = [(m.start(), int(m.group(1))) for m in pat.finditer(zone)]
    claims = {}
    for i, (pos, no) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(zone)
        body = re.sub(r"【청구항\s*\d+】", "", zone[pos:end]).strip()
        claims[no] = body
    return claims


def split_limitations(body):
    """세미콜론/및/를 포함하는 경계로 한정 후보 분리"""
    parts = []
    for chunk in re.split(r";\s*|;\n", body):
        chunk = re.sub(r"^\s*(및|와|과)\s+", "", chunk.strip())
        chunk = chunk.strip(" \n\r.·")
        # 결어부("…를 포함하는 ~ 장치")는 한정이 아니므로 제외
        if re.match(r"^[를을]?\s*(포함하는|이루어지는|구성되는)", chunk):
            continue
        if len(chunk.replace(" ", "")) >= 6:
            parts.append(re.sub(r"\s+", " ", chunk))
    return parts


def guess_type(lim):
    if re.search(r"단계\s*$|단계[를은는이가]?", lim[-12:]):
        return "단계"
    if re.search(r"(경우|때|되면|하면|도달한|초과하는|미만)", lim):
        return "조건"
    if re.search(r"(하도록|하기 위한|제어하는|판단하는|감지하는|측정하는)", lim):
        return "기능"
    return "구조"


def to_ledger_md(claims):
    lines = [
        "# 원자적 한정 원장 (Limitation Ledger) — 초안 골격",
        "",
        "근거·회피 열은 발명자 인터뷰와 상세설명 작성 단계에서 채운다.",
        "",
        "| 한정 ID | 청구항 | 정확한 문언 | 유형 | 상세설명·도면 근거 | 필수성 | 회피 가능성 메모 |",
        "|---|---|---|---|---|---|---|",
    ]
    for no in sorted(claims):
        lims = split_limitations(claims[no])
        for i, lim in enumerate(lims, 1):
            t = guess_type(lim)
            lines.append(
                f"| L{no}-{i} | {no} | {lim} | {t} | [확인 필요] | [확인 필요] | [확인 필요] |"
            )
    lines.append("")
    lines.append(f"- 총 한정 수: {sum(len(split_limitations(b)) for b in claims.values())}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="청구항 → 한정 원장 골격 생성기")
    ap.add_argument("file", help="명세서 초안 파일(【청구항 N】 포함)")
    ap.add_argument("-o", "--output", help="원장 저장 경로(md)")
    args = ap.parse_args(argv)
    with open(args.file, encoding="utf-8") as fh:
        claims = parse_claims(fh.read())
    if not claims:
        print("청구항을 찾지 못했습니다.", file=sys.stderr)
        return 1
    md = to_ledger_md(claims)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(md)
        print(f"원장 저장: {args.output} (청구항 {len(claims)}개)")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
