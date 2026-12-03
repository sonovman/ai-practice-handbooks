# -*- coding: utf-8 -*-
"""S4 엔지니어 답변 점검: 누가·언제·무엇을 근거로 답했는지, 안 온 답, '추정' 답, 쟁점별 상태.
사용: python tools/answers_check.py [--questions case/questions.csv] [--answers case/answers.csv] [--out work/answers_summary.md]"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_csv, write_text, report, split_bar, ROOT


def check(questions, answers, issues=()):
    res, by_q = [], {a["q_id"]: a for a in answers}
    qids = {q["q_id"] for q in questions}
    for a in answers:
        if a["q_id"] not in qids:
            res.append(("주의", a["q_id"], "질문지에 없는 번호의 답변"))
        miss = [k for k, lab in (("respondent", "답변자"), ("date", "날짜"), ("evidence", "근거자료")) if not a.get(k)]
        if miss:
            res.append(("주의" if miss == ["evidence"] else "실패", a["q_id"], "빠진 칸: " + ", ".join(
                {"respondent": "답변자", "date": "날짜", "evidence": "근거자료"}[m] for m in miss)))
        if a.get("confidence") in ("추정", "모름"):
            res.append(("주의", a["q_id"], f"확인 정도 '{a['confidence']}' — 서면의 근거로 쓰기 전에 다시 확인"))
    for q in questions:
        if q["q_id"] not in by_q:
            res.append(("주의", q["q_id"], f"답변 없음 (쟁점 {q.get('issue','')})"))
    status = {}
    for q in questions:
        a = by_q.get(q["q_id"])
        s = "확인" if a and a.get("confidence") == "확인" else ("추정" if a else "미회신")
        status.setdefault(q.get("issue", "?"), []).append((q["q_id"], s))
    return res, status


def summary(status, by_q):
    lines = ["# 엔지니어 답변 현황\n", "| 쟁점 | 질문 | 상태 | 답변 요지 |", "|---|---|---|---|"]
    for iss, qs in status.items():
        for qid, s in qs:
            lines.append(f"| {iss} | {qid} | {s} | {by_q.get(qid, {}).get('answer', '')} |")
    return "\n".join(lines) + "\n"


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("--questions", default=str(ROOT / "case/questions.csv"))
    a.add_argument("--answers", default=str(ROOT / "case/answers.csv"))
    a.add_argument("--out", default=str(ROOT / "work/answers_summary.md"))
    n = a.parse_args()
    qs, ans = read_csv(n.questions), read_csv(n.answers)
    if not qs:
        print("질문지(case/questions.csv)가 없습니다. G2 승인 뒤 work/T3/questions.csv를 case/로 복사하세요.")
        return 1
    res, status = check(qs, ans)
    write_text(n.out, summary(status, {x["q_id"]: x for x in ans}))
    print(f"질문 {len(qs)} · 답변 {len(ans)} → {n.out}")
    return report(res, "답변 점검")


if __name__ == "__main__":
    sys.exit(main())
