#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""calibration.py — 확신 보정 점검 (표준 라이브러리만)

"나는 이게 맞을 확률이 70%라고 본다"를 적어 두고 결과와 맞춰 보면,
내 확신이 실제 적중률보다 높은지(과신) 낮은지(과소) 알 수 있다.

입력 CSV 열: 확신(50~100, 70%, 0.7 모두 가능), 결과(맞음/틀림, O/X, 1/0)
  · 주간 루틴 기록(forms/04-주간-루틴.csv)도 그대로 넣을 수 있다.
출력: Brier 점수(0에 가까울수록 좋음), 평균 확신 대 실제 적중률, 구간별 표.

사용: python tools/calibration.py 기록.csv [--out 결과.md]
종료 코드: 0 정상 · 1 표본 부족(10개 미만) · 2 입력 오류
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import pick, read_csv, setup_stdout, to_outcome, to_prob, write_text  # noqa: E402

BINS = [(0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]


def analyze(pairs):
    n = len(pairs)
    if n == 0:
        return None
    brier = sum((p - o) ** 2 for p, o in pairs) / n
    mean_p = sum(p for p, _ in pairs) / n
    acc = sum(o for _, o in pairs) / n
    table = []
    for lo, hi in BINS:
        sub = [(p, o) for p, o in pairs if lo <= p < hi]
        if sub:
            table.append({
                "range": "%d~%d%%" % (lo * 100, min(hi, 1.0) * 100),
                "n": len(sub),
                "conf": sum(p for p, _ in sub) / len(sub),
                "hit": sum(o for _, o in sub) / len(sub),
            })
    low = [(p, o) for p, o in pairs if p < 0.5]
    return {"n": n, "brier": brier, "mean_conf": mean_p, "accuracy": acc,
            "gap": mean_p - acc, "table": table, "below_50": len(low)}


def verdict(r):
    g = r["gap"]
    if g > 0.10:
        return "과신: 확신이 실제 적중률보다 %.0f%%p 높습니다. 90%%라고 적기 전에 반대 근거 하나를 찾는 습관을 들이세요." % (g * 100)
    if g < -0.10:
        return "과소 확신: 실제로는 더 잘 맞힙니다(%.0f%%p). 근거가 있으면 더 분명히 말해도 됩니다." % (-g * 100)
    return "보정 양호: 확신과 적중률 차이가 10%p 이내입니다."


def to_md(r, name):
    L = ["# 확신 보정 — %s" % name, "",
         "표본 %d개 · Brier %.3f (0에 가까울수록 좋음, 늘 50%%라고 하면 0.250)" % (r["n"], r["brier"]),
         "평균 확신 %.0f%% · 실제 적중률 %.0f%%" % (r["mean_conf"] * 100, r["accuracy"] * 100), "",
         "**%s**" % verdict(r), "",
         "| 확신 구간 | 개수 | 평균 확신 | 실제 적중 |", "|---|---|---|---|"]
    for t in r["table"]:
        L.append("| %s | %d | %.0f%% | %.0f%% |" % (t["range"], t["n"], t["conf"] * 100, t["hit"] * 100))
    if r["below_50"]:
        L.append("")
        L.append("- 50% 미만으로 적은 %d개는 '틀릴 것 같다'는 뜻이라 구간표에서 뺐습니다(Brier에는 포함)." % r["below_50"])
    if r["n"] < 10:
        L += ["", "- 표본이 10개 미만이라 결론을 내리기 이릅니다. 40개 이상 모아 보세요."]
    return "\n".join(L) + "\n"


def main(argv=None):
    setup_stdout()
    ap = argparse.ArgumentParser(description="확신 보정 점검")
    ap.add_argument("csv")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        rows = read_csv(a.csv)
    except (OSError, ValueError) as e:
        print("입력 오류: %s" % e)
        return 2
    pairs = []
    for row in rows:
        p = to_prob(pick(row, "확신", "confidence", "확신%"))
        o = to_outcome(pick(row, "결과", "outcome", "정답여부"))
        if p is not None and o is not None:
            pairs.append((p, o))
    r = analyze(pairs)
    if r is None:
        print("입력 오류: 확신·결과가 모두 적힌 행이 없습니다.")
        return 2
    out = to_md(r, os.path.splitext(os.path.basename(a.csv))[0])
    if a.out:
        write_text(a.out, out)
        print("저장: %s" % a.out)
    else:
        print(out)
    return 1 if r["n"] < 10 else 0


if __name__ == "__main__":
    sys.exit(main())
