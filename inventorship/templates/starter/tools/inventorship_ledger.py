#!/usr/bin/env python3
"""기여 장부(CSV)로 발명자·공동발명자·디자인 창작자를 잠정 판별합니다 (핸드북 52).

  python tools/inventorship_ledger.py work/ledger.csv
  python tools/inventorship_ledger.py work/ledger.csv --report work/report.md --json work/report.json --strict

장부 한 줄 = '요소 하나 × 기여자 한 명 × 기여 한 가지'입니다. 열 이름(첫 줄):
  권리, 요소ID, 요소, 구분, 공지, 기여자, 소속, 기여유형, 협업, 증거, 메모
  - 권리     특허 | 실용신안 | 디자인 (출원마다 따로 판단)
  - 구분     핵심 | 부가 | 대안 | 삭제   (신고 단계는 핵심·부가, 청구항 단계는 독립항=핵심·종속항=부가)
  - 공지     예 | 아니오 | 모름        (선행조사 결과 이미 알려진 구성인가)
  - 소속     사내 | 외부 | 외부(양도계약)
  - 기여유형 아래 TYPES 참조
  - 협업     예 | 아니오               (공동의 목표를 알고 서로 소통했는가)
  - 증거     날짜가 남은 기록(연구노트·회의록·커밋·메일·스케치 파일)

이 도구는 '판단 보조'입니다. 법적 판단을 대신하지 않으며, 결과는 언제나 '잠정'입니다.
표준 라이브러리만 씁니다.
"""
import argparse
import csv
import json
import sys
from collections import OrderedDict
from pathlib import Path

COLUMNS = ["권리", "요소ID", "요소", "구분", "공지", "기여자", "소속", "기여유형", "협업", "증거", "메모"]
RIGHTS = ("특허", "실용신안", "디자인")
KINDS = ("핵심", "부가", "대안", "삭제")

# 기여유형 → (판정 방향, 설명, 근거)
TYPES = OrderedDict([
    ("착상", ("+", "구체적 해결 수단(구조·방법·조성·알고리즘)을 처음 제시", "대법원 2009다75178 · Pannu")),
    ("보완", ("+", "다른 사람의 착상에 새로운 구체적 수단을 부가·보완", "대법원 2009다75178")),
    ("실험완성", ("+", "예측이 어려운 분야에서 실험으로 구성을 확정하거나, 시제품 단계에서 새 해결 수단을 고안", "대법원 2011다77313 · 2003후373")),
    ("조언지도", ("+", "구체적 조언·지도로 발명(창작)을 가능하게 함", "대법원 2009다75178 · 2024후11606")),
    ("디자인착상", ("+", "미감을 일으키는 형태를 처음 착상(스케치 등)", "대법원 2024후11606 · Hoop v. Hoop")),
    ("디자인화", ("+", "착상을 스케치·모형·시안 검토로 디자인화하거나 미감에 영향을 주는 구체적 형태를 제공", "대법원 2024후11606")),
    ("목표제시", ("-", "과제·목표·문제만 제시", "대법원 2011다67705 · MPEP 2109")),
    ("관리", ("-", "일반적 관리·일정·예산 승인", "대법원 2009다75178")),
    ("지원", ("-", "자금·설비 제공, 후원·위탁", "대법원 2009다75178")),
    ("지시구현", ("-", "지시대로 제작·코딩·도면화·측정·데이터 정리", "Burroughs Wellcome · Hoop v. Hoop")),
    ("통상변형", ("-", "통상의 기술자(디자이너)가 흔히 하는 부가·삭제·변경", "대법원 2009후2463 · 2022후10401")),
    ("공지설명", ("-", "이미 알려진 원리·부품·소재를 설명", "Hess v. ACS · Pannu ③")),
    ("대안언급", ("?", "명세서에 한 번 나오는 대안을 말함", "HIP v. Hormel (Pannu ②)")),
    ("AI출력", ("x", "AI가 만든 출력(도구)", "Thaler v. Vidal · USPTO 2025 지침")),
])
AI_NAMES = {"ai", "chatgpt", "claude", "gemini", "copilot", "생성형ai", "생성형 ai", "인공지능"}
DESIGN_TYPES = {"디자인착상", "디자인화"}
TECH_ONLY = {"착상", "보완", "실험완성"}


def norm(s):
    return (s or "").strip()


def read_ledger(path):
    """CSV를 읽어 (행 목록, 오류 목록)을 돌려줍니다. 엑셀에서 저장한 BOM도 받습니다."""
    rows, errs = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            return [], ["열이 없습니다: " + ", ".join(missing)]
        for i, r in enumerate(reader, start=2):
            r = {k: norm(r.get(k)) for k in COLUMNS}
            if not any(r.values()):
                continue
            r["_line"] = i
            r["_blank"] = not r["기여자"] and not r["기여유형"]  # 아직 인터뷰하지 않은 요소 줄
            if r["권리"] not in RIGHTS:
                errs.append("{}행 권리 '{}' → 특허·실용신안·디자인 중 하나".format(i, r["권리"]))
            if r["구분"] not in KINDS:
                errs.append("{}행 구분 '{}' → 핵심·부가·대안·삭제 중 하나".format(i, r["구분"]))
            if r["_blank"]:
                rows.append(r)
                continue
            if r["기여유형"] not in TYPES:
                errs.append("{}행 기여유형 '{}' → {}".format(i, r["기여유형"], "·".join(TYPES)))
            if not r["기여자"]:
                errs.append("{}행 기여자가 비어 있습니다".format(i))
            rows.append(r)
    return rows, errs


HABIT_WORDS = ("팀장이라", "직급", "관례", "기여율", "%", "만들었으므로", "그렸으므로", "공로", "사기", "예우", "참석")


def is_ai(name):
    n = name.replace(" ", "").lower()
    return n in {a.replace(" ", "") for a in AI_NAMES} or any(k in n for k in ("gpt", "claude", "gemini", "copilot"))


def judge_row(r):
    """한 줄의 잠정 판정: ('후보'|'경계'|'불인정'|'제외'|'오류', 이유, 근거)."""
    t = r["기여유형"]
    sign, desc, basis = TYPES.get(t, ("?", "알 수 없는 유형", ""))
    if is_ai(r["기여자"]) or sign == "x":
        return ("오류", "AI는 발명자·창작자가 될 수 없습니다. 이 출력을 고르고·고치고·검증해 구체화한 사람을 기여자로 다시 적으세요", basis or "Thaler v. Vidal")
    if r["구분"] == "삭제":
        return ("제외", "삭제된 청구항(요소)에만 관련된 기여입니다. 남은 청구항 기준으로 다시 판단하고 필요하면 발명자 정정을 검토합니다", "특허법 시행규칙 제28조 · 37 C.F.R. 1.48")
    if sign == "-":
        return ("불인정", desc, basis)
    if sign == "?":
        return ("경계", desc + " — 발명 전체에 비추어 질적으로 사소한지 확인", basis)
    # sign == "+"
    if r["권리"] == "디자인" and t in TECH_ONLY and "외관" not in r["메모"]:
        return ("경계", "기술적 기여가 외관(미감)에 드러나는지 확인 — 디자인은 보이는 형태의 창작만 셉니다", "디자인보호법 제2조 제1호 · 제3조")
    if r["권리"] != "디자인" and t in DESIGN_TYPES:
        return ("경계", "외관 착상은 특허 청구항의 기술적 구성 기여가 아닐 수 있습니다. 같은 사람을 디자인 출원에서 따로 판단하세요", "Hoop v. Hoop · 특허법 제2조 제1호")
    if r["공지"] == "예":
        return ("불인정", "이미 알려진 구성에 대한 기여입니다. 결합 자체가 새롭다면 '결합'을 별도 요소로 적어 다시 판단하세요", "Pannu ③ · Nartron · 대법원 2009후2463")
    if r["구분"] == "대안":
        return ("경계", "명세서의 대안 수준인지 확인", "HIP v. Hormel (Pannu ②)")
    note = desc
    if t == "실험완성":
        note += " — 착상이 이미 완성돼 있었다면 확인 실험에 그칩니다(분야의 예측 가능성 확인)"
        basis = basis + " · Burroughs Wellcome"
    if r["공지"] == "모름":
        note += " — 선행조사 전이라 잠정"
    return ("후보", note, basis)


def analyze(rows):
    """권리별·사람별 판정과 경고를 계산합니다."""
    out = OrderedDict()
    for right in RIGHTS:
        rs = [r for r in rows if r["권리"] == right]
        if not rs:
            continue
        people = OrderedDict()
        elements = OrderedDict()
        flags = []
        for r in rs:
            if r["_blank"]:
                elements.setdefault(r["요소ID"], {"요소": r["요소"], "구분": r["구분"], "공지": r["공지"], "cells": OrderedDict()})
                continue
            v, why, basis = judge_row(r)
            r["_verdict"], r["_why"], r["_basis"] = v, why, basis
            p = people.setdefault(r["기여자"], {"소속": r["소속"], "rows": []})
            p["rows"].append(r)
            if r["소속"] and not p["소속"]:
                p["소속"] = r["소속"]
            e = elements.setdefault(r["요소ID"], {"요소": r["요소"], "구분": r["구분"], "공지": r["공지"], "cells": OrderedDict()})
            prev = e["cells"].get(r["기여자"])
            e["cells"][r["기여자"]] = best(prev, v)
        # 사람별 결론
        for name, p in people.items():
            vs = [r["_verdict"] for r in p["rows"]]
            if "오류" in vs:
                p["결론"] = "오류"
            elif "후보" in vs:
                p["결론"] = "발명자 후보" if right != "디자인" else "창작자 후보"
            elif "경계" in vs:
                p["결론"] = "검토 필요"
            else:
                p["결론"] = "비발명자" if right != "디자인" else "비창작자"
        cands = [n for n, p in people.items() if p["결론"].endswith("후보")]
        # 경고
        for name, p in people.items():
            if p["결론"] == "오류":
                flags.append("[오류] '{}' — AI는 발명자가 될 수 없습니다. 사람 착상자를 찾아 다시 적으세요.".format(name))
        for eid, e in elements.items():
            if e["구분"] == "핵심" and e["공지"] != "예" and "후보" not in e["cells"].values():
                flags.append("[확인] 핵심 요소 {}({})에 착상자가 없습니다 — 누가 처음 구체적 수단을 냈는지 물어보세요.".format(eid, e["요소"]))
        for name in cands:
            p = people[name]
            if p["소속"] == "외부":
                flags.append("[위험] 외부인 '{}'이(가) 후보입니다. 양도(귀속) 계약이 없으면 권리 공유 문제가 생깁니다 — 계약 확인.".format(name))
            if any(r["_verdict"] == "후보" and not r["증거"] for r in p["rows"]):
                flags.append("[증거] '{}'의 후보 기여에 날짜 남은 기록이 비어 있습니다 — 보강증거를 붙이세요.".format(name))
            if len(cands) > 1 and any(r["협업"] == "아니오" for r in p["rows"] if r["_verdict"] == "후보"):
                flags.append("[협업] '{}'의 기여는 협업 없이 이뤄졌다고 적혀 있습니다 — 공동발명(창작)이 성립하지 않을 수 있습니다(별도 발명·선후 관계 검토).".format(name))
        for r in rs:
            if r.get("_verdict") == "후보" and any(w in r["메모"] for w in HABIT_WORDS):
                flags.append("[근거] {}행 '{}' — 메모에 직급·관례·작업량 근거가 보입니다. 그 사람이 {}의 구체적 수단을 처음 냈는지 다시 물으세요.".format(r["_line"], r["기여자"], r["요소ID"]))
        if any(r["공지"] == "모름" and r.get("_verdict") == "후보" for r in rs):
            flags.append("[잠정] 공지 여부 '모름'인 요소가 있습니다 — 선행조사 뒤 다시 돌리세요.")
        if len(cands) == 0:
            verdict = "판단 보류 — 후보가 없습니다"
        elif len(cands) == 1:
            verdict = "단독 {} 후보: {}".format("창작" if right == "디자인" else "발명", cands[0])
        else:
            verdict = "공동{} 후보: {}".format("창작" if right == "디자인" else "발명", ", ".join(cands))
        out[right] = {"verdict": verdict, "candidates": cands, "people": people, "elements": elements, "flags": flags}
    return out


RANK = {None: -1, "제외": 0, "불인정": 1, "경계": 2, "후보": 3, "오류": 4}


def best(a, b):
    return b if RANK.get(b, 0) >= RANK.get(a, -1) else a


MARK = {"후보": "●", "경계": "◐", "불인정": "○", "제외": "–", "오류": "✕"}


def render_md(result, title="기여 장부 판별 결과"):
    L = ["# " + title, "", "> 잠정 판단입니다. 최종 발명자(창작자)는 청구범위 확정 뒤 지식재산 부서·변리사가 정합니다.", ""]
    for right, res in result.items():
        L += ["## {} — {}".format(right, res["verdict"]), ""]
        if not res["people"]:
            L += ["(아직 기여자를 적지 않았습니다 — 질문지로 인터뷰한 뒤 장부를 채우세요.)", ""]
            L += ["| 요소 | 구분 | 공지 |", "|---|---|---|"]
            L += ["| {} {} | {} | {} |".format(eid, e["요소"], e["구분"], e["공지"] or "-") for eid, e in res["elements"].items()]
            L += [""]
            if res["flags"]:
                L += ["확인할 것", ""] + ["- " + f for f in res["flags"]] + [""]
            continue
        L += ["| 기여자 | 소속 | 결론 | 근거가 된 기여 |", "|---|---|---|---|"]
        for name, p in res["people"].items():
            key = [r for r in p["rows"] if r["_verdict"] in ("후보", "오류")] or [r for r in p["rows"] if r["_verdict"] == "경계"] or p["rows"]
            why = "; ".join("{} {}: {} ({})".format(r["요소ID"], r["기여유형"], r["_why"], r["_basis"]) for r in key[:2])
            L.append("| {} | {} | **{}** | {} |".format(name, p["소속"] or "-", p["결론"], why))
        names = list(res["people"].keys())
        L += ["", "요소별 표 — ● 후보 ◐ 검토 ○ 불인정 – 제외 ✕ 오류", "", "| 요소 | 구분 | 공지 | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
        for eid, e in res["elements"].items():
            cells = [MARK.get(e["cells"].get(n), "") for n in names]
            L.append("| {} {} | {} | {} | {} |".format(eid, e["요소"], e["구분"], e["공지"] or "-", " | ".join(cells)))
        L += [""]
        if res["flags"]:
            L += ["확인할 것", ""] + ["- " + f for f in res["flags"]] + [""]
    return "\n".join(L).rstrip() + "\n"


def to_json(result):
    j = OrderedDict()
    for right, res in result.items():
        j[right] = {
            "verdict": res["verdict"],
            "candidates": res["candidates"],
            "people": {n: {"소속": p["소속"], "결론": p["결론"]} for n, p in res["people"].items()},
            "flags": res["flags"],
        }
    return j


def main(argv=None):
    ap = argparse.ArgumentParser(description="기여 장부로 발명자·공동발명자·디자인 창작자를 잠정 판별")
    ap.add_argument("ledger")
    ap.add_argument("--report", help="결과 Markdown 저장 경로")
    ap.add_argument("--json", help="결과 JSON 저장 경로")
    ap.add_argument("--title", default="기여 장부 판별 결과")
    ap.add_argument("--strict", action="store_true", help="오류·착상자 없는 핵심 요소·관례 근거가 있으면 종료코드 1")
    a = ap.parse_args(argv)
    rows, errs = read_ledger(a.ledger)
    if errs:
        sys.stderr.write("장부 형식 오류\n" + "\n".join("- " + e for e in errs) + "\n")
        return 2
    result = analyze(rows)
    md = render_md(result, a.title)
    if a.report:
        Path(a.report).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps(to_json(result), ensure_ascii=False, indent=2), encoding="utf-8")
    sys.stdout.write(md)
    bad = any(f.startswith(("[오류]", "[확인]", "[근거]")) for res in result.values() for f in res["flags"])
    return 1 if (a.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
