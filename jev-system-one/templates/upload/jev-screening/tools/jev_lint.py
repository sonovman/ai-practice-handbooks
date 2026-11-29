#!/usr/bin/env python3
"""jev_lint.py — Jev 질문 설계(spec JSON) 점검 (표준 라이브러리만, 호출 없음)

Jev는 '쓰인 그대로' 판단하고, 계산·날짜·여러 판단을 한 질문에 몰아넣는 일에 약합니다.
보내기 전에 질문 설계를 점검해 흔한 실수를 막습니다.

  python tools/jev_lint.py specs/patent-screen.json
종료 코드: 0 정상 · 1 경고 · 2 오류
"""
import json
import re
import sys

TYPES = {"noul", "choice", "score", "box"}
MATH = re.compile(r"\b(how many|count|sum|average|date|before|after)\b|날짜|며칠|몇 개|개수|합계|평균", re.I)
MULTI = re.compile(r"\b(and|or)\b|및|그리고|또는|이거나", re.I)
NEG = re.compile(r"\b(not|no|never|without)\b.*\b(not|no|never|without)\b|않지 않|아니지 않", re.I)


def lint(spec):
    out = []
    qs = spec.get("questions", spec)
    if not isinstance(qs, dict) or not qs:
        return [("ERROR", "-", "questions 객체가 비어 있습니다")]
    has_choice = False
    nouls = []
    for qid, q in qs.items():
        t = q.get("type")
        ins = q.get("instructions", "") or ""
        if t not in TYPES:
            out.append(("ERROR", qid, f"type '{t}'은(는) 지원하지 않습니다(noul·choice·score·box)"))
            continue
        if not ins.strip():
            out.append(("WARN", qid, "instructions가 비어 있습니다 — 무엇을 판단할지 한 문장으로"))
        if MATH.search(ins):
            out.append(("WARN", qid, "개수·계산·날짜 비교로 보입니다 — Jev가 약한 영역, 코드로 처리하세요"))
        if NEG.search(ins):
            out.append(("WARN", qid, "이중 부정으로 보입니다 — 긍정문 한 번으로 바꾸세요"))
        if t == "noul":
            nouls.append(qid)
            if len(MULTI.findall(ins)) >= 2:
                out.append(("WARN", qid, "한 Noul에 판단이 여러 개 섞였을 수 있습니다 — 질문을 나누고 결합은 코드로"))
            c = q.get("criteria")
            if c is not None and (not isinstance(c, dict) or set(c) - {"true", "false"}):
                out.append(("ERROR", qid, "Noul criteria는 true·false 키만 씁니다"))
        elif t == "choice":
            has_choice = True
            c = q.get("criteria")
            if not isinstance(c, dict) or not (1 <= len(c) <= 255):
                out.append(("ERROR", qid, "Choice criteria는 선택지 1~255개를 담은 객체여야 합니다"))
            elif len(c) == 1:
                out.append(("WARN", qid, "선택지가 1개면 판단이 아닙니다 — Noul을 쓰세요"))
            elif any(not v for v in c.values()):
                out.append(("INFO", qid, "설명이 빈 선택지가 있습니다 — 경계가 애매하면 한 줄 설명을 붙이세요"))
        elif t == "score":
            c = q.get("criteria")
            if not isinstance(c, list) or not (1 <= len(c) <= 10):
                out.append(("ERROR", qid, "Score criteria는 단계 1~10개를 담은 순서 있는 배열이어야 합니다(0부터 시작)"))
        elif t == "box":
            out.append(("INFO", qid, "Box는 이미지 요청 헤더(TypeSafe-Danger-Zone-Images)와 assets가 필요합니다"))
    if has_choice and not any("fit" in q or "companion" in q or "해당" in (qs[q].get("instructions", "")) for q in nouls):
        out.append(("INFO", "-", "Choice는 맞는 선택지가 없어도 하나를 고릅니다 — '해당하는 선택지가 있는가' Noul(동반 Noul)을 함께 두세요"))
    r = spec.get("routing", {})
    for k, v in r.items():
        if k in ("drop_below", "keep_above", "choice_conf_min") and not (0 <= v <= 1):
            out.append(("ERROR", "routing", f"{k} 값 {v}는 0~1 사이여야 합니다"))
        elif k == "risk_review" and not (0 <= v <= 9):
            out.append(("ERROR", "routing", f"{k} 값 {v}가 범위를 벗어났습니다"))
    for qid in nouls:
        if f"{qid}.confidence" in json.dumps(spec):
            out.append(("ERROR", qid, "Noul에는 confidence가 없습니다 — noul 확률(0.5 근처=불확실)을 쓰세요"))
    return out


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("사용법: python tools/jev_lint.py <spec.json>")
        return 2
    with open(argv[0], encoding="utf-8") as f:
        spec = json.load(f)
    res = lint(spec)
    label = {"ERROR": "오류", "WARN": "경고", "INFO": "참고"}
    for lv, qid, msg in res:
        print(f"[{label[lv]}] {qid}: {msg}")
    if not res:
        print("정상 — 문제를 찾지 못했습니다")
    lv = {r[0] for r in res}
    return 2 if "ERROR" in lv else 1 if "WARN" in lv else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
