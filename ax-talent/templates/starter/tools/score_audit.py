#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""score_audit.py — 함정 초안 판독 과제 채점 (표준 라이브러리만)

정답 키(key.json)와 지원자 답안(CSV)을 대조해 역량별 점수 근거를 만든다.
- 답안 CSV 열: 위치, 종류, 근거, 심각도, 매칭
  · '매칭'은 평가자가 적는다: 정답 키의 결함 ID(D1…), 함정 아닌 부분 ID(N1…)=오탐,
    '추가'(키에 없지만 타당한 지적), '오탐'(타당하지 않은 지적). 비어 있으면 키워드로 추정만 한다.
- 결과: 역량(A1·A2 등)별 찾은 비율(심각도 가중), 오탐 수, 근거 빈 칸, 1~5점 제안(사람이 확정).

사용: python tools/score_audit.py key.json 답안.csv [--out 결과.md] [--json]
종료 코드: 0 정상 · 1 평가자 확인 필요(추정 매칭·근거 누락) · 2 입력 오류
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import pick, read_csv, read_json, setup_stdout, write_text  # noqa: E402


def suggest_level(ratio, fp):
    """찾은 비율·오탐 수 → 1~5점 제안. 사람이 최종 확정한다."""
    if ratio >= 0.85:
        lv = 5
    elif ratio >= 0.65:
        lv = 4
    elif ratio >= 0.45:
        lv = 3
    elif ratio >= 0.25:
        lv = 2
    else:
        lv = 1
    if fp >= 3:
        lv -= 1
    return max(1, lv)


def guess_match(row, key):
    text = " ".join([pick(row, "위치", "where"), pick(row, "근거", "evidence"), pick(row, "종류", "type")]).lower()
    best, hits = None, 0
    for d in key.get("defects", []) + key.get("non_defects", []):
        kws = [k.lower() for k in d.get("keywords", [])]
        h = sum(1 for k in kws if k and k in text)
        if h > hits:
            best, hits = d["id"], h
    return best if hits >= 2 else None


def score(key, rows):
    defects = {d["id"]: d for d in key.get("defects", [])}
    non = {d["id"] for d in key.get("non_defects", [])}
    found, fp, extra, guessed, no_evidence, unknown = set(), [], [], [], [], []
    for i, r in enumerate(rows, 1):
        m = pick(r, "매칭", "match").upper()
        if not m:
            g = guess_match(r, key)
            if g:
                guessed.append((i, g))
                m = g.upper()
        if not pick(r, "근거", "evidence"):
            no_evidence.append(i)
        if m in defects:
            found.add(m)
        elif m in {n.upper() for n in non} or m == "오탐":
            fp.append(i)
        elif m == "추가":
            extra.append(i)
        else:
            unknown.append(i)
    comps = {}
    for d in defects.values():
        c = d.get("competency", "A1")
        comps.setdefault(c, {"total": 0, "got": 0, "missed": []})
        w = int(d.get("severity", 1))
        comps[c]["total"] += w
        if d["id"] in found:
            comps[c]["got"] += w
        else:
            comps[c]["missed"].append(d["id"])
    all_w = sum(v["total"] for v in comps.values()) or 1
    got_w = sum(v["got"] for v in comps.values())
    result = {
        "rows": len(rows),
        "found": sorted(found),
        "missed": sorted(set(defects) - found),
        "false_positive_rows": fp,
        "extra_rows": extra,
        "unmatched_rows": unknown,
        "guessed": guessed,
        "no_evidence_rows": no_evidence,
        "weighted_ratio": round(got_w / all_w, 3),
        "competencies": {},
    }
    for c, v in sorted(comps.items()):
        ratio = v["got"] / v["total"] if v["total"] else 0
        result["competencies"][c] = {
            "ratio": round(ratio, 3),
            "missed": v["missed"],
            "suggested_level": suggest_level(ratio, len(fp)),
        }
    return result


def to_md(key, res, name):
    defects = {d["id"]: d for d in key.get("defects", [])}
    L = ["# 판독 과제 채점 — %s" % name, "",
         "과제: %s  " % key.get("task", "-"),
         "답안 행 %d · 찾은 결함 %d/%d · 심각도 가중 %.0f%% · 오탐 %d · 추가 지적 %d" % (
             res["rows"], len(res["found"]), len(defects), res["weighted_ratio"] * 100,
             len(res["false_positive_rows"]), len(res["extra_rows"])), "",
         "| 역량 | 찾은 비율(가중) | 놓친 결함 | 제안 점수 |", "|---|---|---|---|"]
    for c, v in res["competencies"].items():
        L.append("| %s | %.0f%% | %s | %d |" % (c, v["ratio"] * 100, ", ".join(v["missed"]) or "-", v["suggested_level"]))
    L += ["", "## 놓친 결함"]
    for m in res["missed"]:
        d = defects[m]
        L.append("- %s [%s·심각도 %s] %s — %s" % (m, d.get("type", ""), d.get("severity", 1), d.get("where", ""), d.get("desc", "")))
    if not res["missed"]:
        L.append("- 없음")
    L += ["", "## 평가자 확인"]
    if res["guessed"]:
        L.append("- 키워드로 추정한 매칭(확정 필요): " + ", ".join("%d행→%s" % g for g in res["guessed"]))
    if res["no_evidence_rows"]:
        L.append("- 근거 칸이 빈 행: " + ", ".join(map(str, res["no_evidence_rows"])))
    if res["unmatched_rows"]:
        L.append("- 매칭이 정해지지 않은 행: " + ", ".join(map(str, res["unmatched_rows"])))
    if not (res["guessed"] or res["no_evidence_rows"] or res["unmatched_rows"]):
        L.append("- 없음")
    L += ["", "> 제안 점수는 찾은 비율과 오탐으로 계산한 참고값입니다. 근거의 질을 보고 평가자가 확정합니다."]
    return "\n".join(L) + "\n"


def main(argv=None):
    setup_stdout()
    ap = argparse.ArgumentParser(description="함정 초안 판독 과제 채점")
    ap.add_argument("key")
    ap.add_argument("answer")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        key = read_json(a.key)
        rows = read_csv(a.answer)
    except (OSError, ValueError) as e:
        print("입력 오류: %s" % e)
        return 2
    if not key.get("defects"):
        print("입력 오류: 정답 키에 defects가 없습니다.")
        return 2
    res = score(key, rows)
    name = os.path.splitext(os.path.basename(a.answer))[0]
    out = json.dumps(res, ensure_ascii=False, indent=2) if a.json else to_md(key, res, name)
    if a.out:
        write_text(a.out, out)
        print("저장: %s" % a.out)
    else:
        print(out)
    return 1 if (res["guessed"] or res["no_evidence_rows"] or res["unmatched_rows"]) else 0


if __name__ == "__main__":
    sys.exit(main())
