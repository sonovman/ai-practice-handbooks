#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pseudonym.py — 외부 AI API로 보내기 전 이름을 가명으로 바꾸고, 받은 글에서 되돌리는 도구 (표준 라이브러리만)

학생·고객 이름처럼 개인을 알아볼 수 있는 값을 '학생01'처럼 바꿔 보내고,
대응표(map)는 내 PC에만 둔다. API 응답 속 가명은 다시 실명으로 되돌린다.

  mask   : CSV의 지정 열(기본 '이름')을 가명으로 → 가명 CSV + 대응표 JSON
  text   : 글 속 실명을 대응표로 가명 처리(프롬프트에 넣기 전)
  unmask : 글 속 가명을 대응표로 실명 복원(응답을 받은 뒤)

주의: 이름만 바꾸는 도구다. 생년월일·주소·연락처·건강 정보처럼 다른 식별 정보는 아예 보내지 않는다.

예)
  python tools/pseudonym.py mask examples/students.csv --column 이름 --map work/name-map.json -o work/students-masked.csv
  python tools/pseudonym.py text "김하늘 학생은 발표를 잘한다" --map work/name-map.json
  python tools/pseudonym.py unmask "학생01은 발표를 잘한다" --map work/name-map.json
"""
import argparse
import csv
import io
import json
import os
import re
import sys


def load_map(path):
    if path and os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"prefix": "학생", "real_to_alias": {}}


def save_map(path, m):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


def alias_for(m, real):
    r2a = m["real_to_alias"]
    if real not in r2a:
        r2a[real] = f"{m.get('prefix', '학생')}{len(r2a) + 1:02d}"
    return r2a[real]


def mask_csv(text, column, m):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return "", 0
    if column not in rows[0]:
        raise KeyError(f"열 '{column}'이 없습니다. 있는 열: {', '.join(rows[0].keys())}")
    for r in rows:
        name = (r.get(column) or "").strip()
        if name:
            r[column] = alias_for(m, name)
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue(), len(rows)


def _replace_all(text, pairs):
    # 긴 것부터 바꿔 '김하늘'과 '김하'가 겹칠 때도 안전하게
    for src, dst in sorted(pairs, key=lambda p: -len(p[0])):
        if src:
            text = re.sub(re.escape(src), dst, text)
    return text


def mask_text(text, m):
    return _replace_all(text, list(m["real_to_alias"].items()))


def unmask_text(text, m):
    pairs = [(a, r) for r, a in m["real_to_alias"].items()]
    return _replace_all(text, pairs)


def leftover_names(text, m):
    """가명 처리 뒤에도 실명이 남아 있는지 확인."""
    return sorted(r for r in m["real_to_alias"] if r and r in text)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    p = argparse.ArgumentParser(description="이름 가명 처리·복원")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("mask")
    a.add_argument("csv")
    a.add_argument("--column", default="이름")
    a.add_argument("--map", required=True)
    a.add_argument("-o", "--output", required=True)
    a.add_argument("--prefix", default=None, help="가명 머리말(기본 '학생')")
    t = sub.add_parser("text")
    t.add_argument("text")
    t.add_argument("--map", required=True)
    u = sub.add_parser("unmask")
    u.add_argument("text")
    u.add_argument("--map", required=True)
    args = p.parse_args(argv)

    m = load_map(args.map)
    if args.cmd == "mask":
        if args.prefix:
            m["prefix"] = args.prefix
        with open(args.csv, "r", encoding="utf-8-sig") as f:
            masked, n = mask_csv(f.read(), args.column, m)
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8-sig") as f:
            f.write(masked)
        save_map(args.map, m)
        print(f"가명 처리: {n}행 → {args.output} · 대응표 {len(m['real_to_alias'])}명 → {args.map} (대응표는 외부로 보내지 말 것)")
        return 0
    if args.cmd == "text":
        out = mask_text(args.text, m)
        print(out)
        left = leftover_names(out, m)
        if left:
            print(f"[경고] 실명이 남음: {left}", file=sys.stderr)
            return 1
        return 0
    print(unmask_text(args.text, m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
