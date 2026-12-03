#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""panel_score.py — 평가자 여럿의 채점 모으기 (표준 라이브러리만)

입력 CSV 열: 지원자, 평가자, 항목(A1…C2), 점수(1~5), 근거, 방법(A·B·C·D)
확인하는 것:
  · 평가자 간 차이 2점 이상 → 토의 필요
  · 근거 칸이 빈 점수 → 무효 처리(평균에서 뺌)
  · 항목마다 서로 다른 방법이 2개 미만 → 근거 부족
  · 평가자가 1명뿐인 항목
출력: 지원자별 항목 프로파일(평균), 가중 점수(선택), 확인 목록. 등급 라벨은 붙이지 않는다.

사용: python tools/panel_score.py ratings.csv [--weights 가중치.json] [--out 결과.md]
  가중치.json 예: {"A1": 0.2, "A2": 0.15, ...}  또는 설계 파일(assessment-plan.json)
종료 코드: 0 정상 · 1 확인 필요 항목 있음 · 2 입력 오류
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import pick, read_csv, read_json, setup_stdout, write_text  # noqa: E402

ORDER = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2"]


def load_weights(path):
    if not path:
        return {}
    d = read_json(path)
    if isinstance(d, dict) and "competencies" in d:
        return {c["code"]: float(c.get("weight", 0)) for c in d["competencies"]}
    return {k: float(v) for k, v in d.items()}


def aggregate(rows):
    data = {}
    issues = []
    for i, r in enumerate(rows, 2):
        cand = pick(r, "지원자", "candidate")
        rater = pick(r, "평가자", "rater")
        item = pick(r, "항목", "item").upper()
        try:
            s = int(float(pick(r, "점수", "score")))
        except ValueError:
            issues.append("%d행: 점수가 숫자가 아닙니다" % i)
            continue
        if not 1 <= s <= 5:
            issues.append("%d행: 점수 %d는 1~5 밖입니다" % (i, s))
            continue
        ev = pick(r, "근거", "evidence")
        method = pick(r, "방법", "method").upper()
        cell = data.setdefault(cand, {}).setdefault(item, {"scores": {}, "methods": set(), "invalid": []})
        if not ev:
            cell["invalid"].append(rater)
            continue
        cell["scores"].setdefault(rater, []).append(s)
        if method:
            for m in method.replace("+", ",").replace("/", ",").split(","):
                if m.strip():
                    cell["methods"].add(m.strip())
    return data, issues


def summarize(data, weights):
    out = {}
    for cand, items in data.items():
        prof, flags = {}, []
        for item, c in items.items():
            per_rater = {k: sum(v) / len(v) for k, v in c["scores"].items()}
            if per_rater:
                vals = list(per_rater.values())
                prof[item] = sum(vals) / len(vals)
                if max(vals) - min(vals) >= 2:
                    flags.append("%s: 평가자 차이 %.0f점 → 토의" % (item, max(vals) - min(vals)))
                if len(per_rater) < 2:
                    flags.append("%s: 평가자 1명뿐" % item)
            if c["invalid"]:
                flags.append("%s: 근거 없는 점수 무효(%s)" % (item, ", ".join(c["invalid"])))
            if len(c["methods"]) < 2:
                flags.append("%s: 평가 방법 %d개(2개 이상 필요)" % (item, len(c["methods"])))
        weighted = None
        if weights:
            ws = {k: w for k, w in weights.items() if k in prof}
            tw = sum(ws.values())
            if tw > 0:
                weighted = sum(prof[k] * w for k, w in ws.items()) / tw
        out[cand] = {"profile": prof, "flags": flags, "weighted": weighted}
    return out


def to_md(summary, issues):
    items = [i for i in ORDER if any(i in s["profile"] for s in summary.values())]
    items += sorted({i for s in summary.values() for i in s["profile"]} - set(items))
    L = ["# 평가 패널 집계", "",
         "| 지원자 | " + " | ".join(items) + " | 가중 평균 |",
         "|---" * (len(items) + 2) + "|"]
    for cand in sorted(summary):
        s = summary[cand]
        cells = ["%.1f" % s["profile"][i] if i in s["profile"] else "-" for i in items]
        w = "%.2f" % s["weighted"] if s["weighted"] is not None else "-"
        L.append("| %s | %s | %s |" % (cand, " | ".join(cells), w))
    L += ["", "## 확인할 것"]
    any_flag = False
    for cand in sorted(summary):
        for f in summary[cand]["flags"]:
            L.append("- %s — %s" % (cand, f))
            any_flag = True
    for i in issues:
        L.append("- " + i)
        any_flag = True
    if not any_flag:
        L.append("- 없음")
    L += ["", "> 이 표는 항목별 모양을 보기 위한 것입니다. 등급·합격 여부는 평가자 토의와 근거로 사람이 정합니다."]
    return "\n".join(L) + "\n", any_flag


def main(argv=None):
    setup_stdout()
    ap = argparse.ArgumentParser(description="평가자 채점 집계")
    ap.add_argument("csv")
    ap.add_argument("--weights")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        rows = read_csv(a.csv)
        weights = load_weights(a.weights)
    except (OSError, ValueError) as e:
        print("입력 오류: %s" % e)
        return 2
    data, issues = aggregate(rows)
    if not data:
        print("입력 오류: 읽을 수 있는 채점 행이 없습니다.")
        return 2
    md, flagged = to_md(summarize(data, weights), issues)
    if a.out:
        write_text(a.out, md)
        print("저장: %s" % a.out)
    else:
        print(md)
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
