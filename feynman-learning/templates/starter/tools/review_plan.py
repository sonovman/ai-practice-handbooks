#!/usr/bin/env python3
"""복습 일정 만들기 — 파인만 노트를 '간격을 두고 꺼내 보기'로 오래 기억합니다 (핸드북 50).

  python tools/review_plan.py "LLM의 토큰" --start 2026-12-08
  python tools/review_plan.py "LLM의 토큰" --intervals 1,3,7,14,30,90 --ics work/토큰-복습.ics --md work/토큰-복습.md

간격(일)은 학습한 날로부터 셉니다. 기본값 1·3·7·14·30·90일.
.ics 파일은 Outlook·Google 캘린더·Apple 캘린더에서 '가져오기'로 일정에 넣을 수 있습니다(종일 일정).
복습 때 할 일: 노트를 보지 않고 한 장 대본을 소리 내어 말해 보기 → 막힌 곳만 노트로 확인 → 대본 고치기.
표준 라이브러리만 씁니다(Python 3.9+).
"""
import argparse
import datetime as dt
import hashlib
import sys
from pathlib import Path

DEFAULT = (1, 3, 7, 14, 30, 90)
TASK = "노트를 덮고 한 장 대본을 소리 내어 말하기 → 막힌 곳만 확인 → 대본 고치기"


def parse_intervals(s):
    vals = []
    for p in str(s).split(","):
        p = p.strip()
        if not p:
            continue
        n = int(p)
        if n <= 0:
            raise ValueError("간격은 1 이상의 정수여야 합니다: " + p)
        vals.append(n)
    if not vals:
        raise ValueError("간격이 비었습니다")
    return sorted(set(vals))


def plan(topic, start, intervals=DEFAULT):
    rows = []
    for i, d in enumerate(intervals, 1):
        day = start + dt.timedelta(days=d)
        rows.append({"round": i, "after": d, "date": day, "task": TASK})
    return rows


def to_markdown(topic, start, rows):
    out = ["# 복습 일정 — " + topic, "", "학습한 날: " + start.isoformat(), "",
           "| 회차 | 날짜 | 간격 | 할 일 | 막힌 곳(기록) |", "|---|---|---|---|---|"]
    for r in rows:
        out.append("| {} | {} | +{}일 | {} |  |".format(r["round"], r["date"].isoformat(), r["after"], r["task"]))
    out += ["", "막힌 곳이 없으면 다음 간격을 늘리고, 막힌 곳이 많으면 그 부분만 파인만 순환(설명 → 빈틈 → 출처 → 다시 쓰기)을 한 번 더 돕니다."]
    return "\n".join(out) + "\n"


def _esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    """RFC 5545: 한 줄 75옥텟 이하로 접기(UTF-8 글자 중간을 자르지 않음)."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        limit = 75 if not out else 74
        if len(cur) + len(b) > limit:
            out.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


def to_ics(topic, rows, stamp=None):
    stamp = stamp or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ai-practice-handbooks//feynman-learning//KO",
             "CALSCALE:GREGORIAN"]
    for r in rows:
        uid = hashlib.sha1("{}|{}".format(topic, r["date"]).encode("utf-8")).hexdigest()[:16]
        end = r["date"] + dt.timedelta(days=1)
        lines += ["BEGIN:VEVENT",
                  "UID:{}@feynman-learning".format(uid),
                  "DTSTAMP:" + stamp,
                  "DTSTART;VALUE=DATE:" + r["date"].strftime("%Y%m%d"),
                  "DTEND;VALUE=DATE:" + end.strftime("%Y%m%d"),
                  "SUMMARY:" + _esc("[복습 {}회] {}".format(r["round"], topic)),
                  "DESCRIPTION:" + _esc(r["task"]),
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(l) for l in lines) + "\r\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="파인만 노트 복습 일정(.md·.ics) 만들기")
    ap.add_argument("topic", help="주제 이름")
    ap.add_argument("--start", help="학습한 날 YYYY-MM-DD (기본: 오늘)")
    ap.add_argument("--intervals", default=",".join(str(d) for d in DEFAULT), help="간격(일), 쉼표로 구분")
    ap.add_argument("--md", help="표를 저장할 .md 경로")
    ap.add_argument("--ics", help="캘린더 파일(.ics) 경로")
    a = ap.parse_args(argv)
    start = dt.date.fromisoformat(a.start) if a.start else dt.date.today()
    rows = plan(a.topic, start, parse_intervals(a.intervals))
    md = to_markdown(a.topic, start, rows)
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(md, encoding="utf-8")
    if a.ics:
        Path(a.ics).parent.mkdir(parents=True, exist_ok=True)
        Path(a.ics).write_bytes(to_ics(a.topic, rows).encode("utf-8"))
    sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
