#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""routine_log.py — 주간 훈련 기록 요약 (표준 라이브러리만)

입력: forms/04-주간-루틴.csv 형식
  날짜, 과업, 먼저내답(Y/N), AI사용(없음/힌트/초안/정답), 확신(%), 결과(맞음/틀림/빈칸),
  요구사항대조(Y/N), 원천확인(Y/N), 찾은결함(숫자), 메모
주(월요일 시작)별로 지표를 내고 다음 주 실천을 제안한다. 점수나 등급은 매기지 않는다.

사용: python tools/routine_log.py 기록.csv [--out 결과.md]
종료 코드: 0 정상 · 2 입력 오류
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import pick, read_csv, setup_stdout, to_outcome, to_prob, write_text, yes  # noqa: E402

AI_KINDS = ("없음", "힌트", "초안", "정답")


def parse_date(s):
    s = s.strip().replace(".", "-").replace("/", "-")
    for fmt in ("%Y-%m-%d", "%y-%m-%d"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def week_key(d):
    monday = d - dt.timedelta(days=d.weekday())
    return monday.isoformat()


def summarize(rows):
    weeks, skipped = {}, 0
    for r in rows:
        d = parse_date(pick(r, "날짜", "date"))
        if not d:
            skipped += 1
            continue
        weeks.setdefault(week_key(d), []).append(r)
    out = []
    for wk in sorted(weeks):
        rs = weeks[wk]
        n = len(rs)
        ai = {k: 0 for k in AI_KINDS}
        for r in rs:
            k = pick(r, "AI사용", "ai")
            ai[k if k in ai else "초안"] += 1
        pairs = []
        for r in rs:
            p = to_prob(pick(r, "확신", "confidence"))
            o = to_outcome(pick(r, "결과", "outcome"))
            if p is not None and o is not None:
                pairs.append((p, o))
        defects = 0
        for r in rs:
            try:
                defects += int(float(pick(r, "찾은결함", "defects", default="0") or 0))
            except ValueError:
                pass
        used_ai = n - ai["없음"]
        m = {
            "week": wk, "n": n,
            "first_answer": sum(1 for r in rs if yes(pick(r, "먼저내답", "first"))) / n,
            "ai": ai,
            "answer_ratio": ai["정답"] / n,
            "req_check": (sum(1 for r in rs if yes(pick(r, "요구사항대조", "req")) and pick(r, "AI사용") != "없음") / used_ai) if used_ai else None,
            "source_check": sum(1 for r in rs if yes(pick(r, "원천확인", "source"))) / n,
            "solo": ai["없음"],
            "defects": defects,
            "conf_gap": (sum(p for p, _ in pairs) / len(pairs) - sum(o for _, o in pairs) / len(pairs)) if pairs else None,
            "pairs": len(pairs),
        }
        m["advice"] = advise(m)
        out.append(m)
    return out, skipped


def advise(m):
    a = []
    if m["solo"] == 0:
        a.append("AI 없이 끝까지 한 과업이 없습니다. 월요일에 1개를 지정하고, 막히면 볼 원문 자료를 미리 정하세요.")
    if m["answer_ratio"] > 0.3:
        a.append("AI에게 정답을 받은 비율이 %.0f%%입니다. 힌트 사다리(되묻기→방향→첫 단계→풀이)로 한 칸씩 내려가세요." % (m["answer_ratio"] * 100))
    if m["first_answer"] < 0.7:
        a.append("먼저 내 답을 쓴 비율이 %.0f%%입니다. AI를 열기 전 3줄 개요와 확신 %%를 적으세요." % (m["first_answer"] * 100))
    if m["req_check"] is not None and m["req_check"] < 0.8:
        a.append("AI 결과를 요구사항과 대조한 비율이 %.0f%%입니다. '완료' 보고를 믿지 말고 목록과 한 줄씩 맞춰 보세요." % (m["req_check"] * 100))
    if m["source_check"] < 0.5:
        a.append("원천 확인 비율이 %.0f%%입니다. 제출 전 핵심 수치·인용 1개는 원문으로 역추적하세요." % (m["source_check"] * 100))
    if m["conf_gap"] is not None and m["pairs"] >= 5 and m["conf_gap"] > 0.10:
        a.append("확신이 결과보다 %.0f%%p 높습니다. 90%%라고 쓰기 전에 반대 근거 하나를 찾으세요." % (m["conf_gap"] * 100))
    if not a:
        a.append("좋습니다. 다음 주에는 판독 연습(함정 초안) 1회를 더해 보세요.")
    return a


def pct(x):
    return "-" if x is None else "%.0f%%" % (x * 100)


def to_md(weeks, skipped, name):
    L = ["# 주간 훈련 요약 — %s" % name, "",
         "| 주 시작 | 기록 | 먼저 내 답 | AI 없이 | 힌트 | 초안 | 정답 받음 | 요구사항 대조(AI 사용 시) | 원천 확인 | 찾은 결함 | 확신-적중 차이 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in weeks:
        gap = "-" if m["conf_gap"] is None else "%+.0f%%p (%d개)" % (m["conf_gap"] * 100, m["pairs"])
        L.append("| %s | %d | %s | %d | %d | %d | %d | %s | %s | %d | %s |" % (
            m["week"], m["n"], pct(m["first_answer"]), m["ai"]["없음"], m["ai"]["힌트"], m["ai"]["초안"],
            m["ai"]["정답"], pct(m["req_check"]), pct(m["source_check"]), m["defects"], gap))
    if weeks:
        L += ["", "## 다음 주 실천 (%s 주 기준)" % weeks[-1]["week"]]
        L += ["- " + x for x in weeks[-1]["advice"]]
    if skipped:
        L += ["", "- 날짜를 읽지 못해 뺀 행: %d" % skipped]
    return "\n".join(L) + "\n"


def main(argv=None):
    setup_stdout()
    ap = argparse.ArgumentParser(description="주간 훈련 기록 요약")
    ap.add_argument("csv")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        rows = read_csv(a.csv)
    except (OSError, ValueError) as e:
        print("입력 오류: %s" % e)
        return 2
    weeks, skipped = summarize(rows)
    if not weeks:
        print("입력 오류: 날짜가 있는 기록이 없습니다.")
        return 2
    md = to_md(weeks, skipped, os.path.splitext(os.path.basename(a.csv))[0])
    if a.out:
        write_text(a.out, md)
        print("저장: %s" % a.out)
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
