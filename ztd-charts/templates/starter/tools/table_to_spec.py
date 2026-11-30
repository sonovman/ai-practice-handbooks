#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""table_to_spec.py — 엑셀에서 복사한 표를 ztd-charts JSON spec 뼈대로 (표준 라이브러리만)

차트마다 encoding 채널 이름이 다릅니다. 이 도구가 차트 종류에 맞는 이름을 넣어 줍니다.
  pie·donut·funnel·waffle  → label, value
  bar·lollipop             → x, y
  line·area                → x, y
  waterfall                → label, value, type(첫·끝 행을 "total"로)
  timeline                 → label, start, end
  sankey                   → source, target, value

입력: 엑셀에서 복사한 탭 구분 표(TSV) 또는 CSV. 첫 줄은 머리줄.
실행 예:
  python tools/table_to_spec.py data/sales.tsv --type bar --title "사업부별 달성률" --unit % --out work/bar.json
  python tools/table_to_spec.py data/pl.tsv --type waterfall --total-first --total-last "당분기" --out work/wf.json
결과는 뼈대입니다. 반드시 공식 검사기로 확인하세요:  npx ztd-charts-cli validate work/bar.json --locale ko
"""
import argparse
import csv
import io
import json
import re
import sys

CHANNELS = {
    "pie": ("label", "value"), "donut": ("label", "value"), "funnel": ("label", "value"),
    "waffle": ("label", "value"),
    "bar": ("x", "y"), "lollipop": ("x", "y"), "line": ("x", "y"), "area": ("x", "y"),
    "waterfall": ("label", "value"),
    "timeline": ("label", "start", "end"),
    "sankey": ("source", "target", "value"),
}
NUM_RE = re.compile(r"^[\s]*[-+−]?[\d,]*\.?\d+\s*(%|원|만원|억원|명|건|개|점)?[\s]*$")


def parse_table(text):
    text = text.strip("﻿\r\n ")
    if not text:
        raise ValueError("표가 비어 있습니다.")
    first = text.splitlines()[0]
    delim = "\t" if "\t" in first else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    head = [h.strip() for h in rows[0]]
    if len(set(head)) != len(head) or any(not h for h in head):
        raise ValueError("머리줄에 빈 칸이나 같은 이름이 있습니다: %s" % head)
    out = []
    for r in rows[1:]:
        r = (r + [""] * len(head))[:len(head)]
        out.append({h: to_value(c) for h, c in zip(head, r)})
    return head, out


def to_value(cell):
    s = cell.strip()
    if s == "":
        return None
    if NUM_RE.match(s):
        t = re.sub(r"[,\s%원만억명건개점]", "", s).replace("−", "-")
        try:
            f = float(t)
            return int(f) if f.is_integer() and "." not in t else f
        except ValueError:
            return s
    return s


def is_num_col(rows, col):
    vals = [r[col] for r in rows if r[col] is not None]
    return bool(vals) and all(isinstance(v, (int, float)) for v in vals)


def build(head, rows, ctype, columns=None, highlight=None, title=None, subtitle=None,
          takeaway=None, unit=None, total_first=False, total_last=None, locale="ko-KR"):
    if ctype not in CHANNELS:
        raise ValueError("지원하는 종류: %s (그 밖은 npx ztd-charts-cli example <종류>로 형식을 보세요)" % ", ".join(sorted(CHANNELS)))
    chans = CHANNELS[ctype]
    cols = list(columns) if columns else None
    if not cols:
        cats = [h for h in head if not is_num_col(rows, h)]
        nums = [h for h in head if is_num_col(rows, h)]
        if ctype == "timeline":
            cols = head[:3]
        elif ctype == "sankey":
            cols = (cats[:2] + nums[:1]) if len(cats) >= 2 and nums else head[:3]
        else:
            if not cats or not nums:
                raise ValueError("이름 열(글자)과 값 열(숫자)이 하나씩 필요합니다. --columns 로 지정하세요.")
            cols = [cats[0], nums[0]]
    if len(cols) != len(chans):
        raise ValueError("%s 는 열 %d개가 필요합니다(%s)." % (ctype, len(chans), ", ".join(chans)))
    for c in cols:
        if c not in head:
            raise ValueError("머리줄에 없는 열: %s" % c)
    data = [{c: r[c] for c in cols} for r in rows]
    encoding = dict(zip(chans, cols))
    warnings = []

    if ctype == "waterfall":
        kind = "kind"
        while kind in cols:
            kind += "_"
        encoding["type"] = kind
        if total_first and data:
            data[0][kind] = "total"
        if total_last:
            name = total_last if isinstance(total_last, str) else "합계"
            if data and str(data[-1][cols[0]]) == name:
                data[-1][kind] = "total"
                data[-1].pop(cols[1], None)
            else:
                data.append({cols[0]: name, kind: "total"})
        if not total_first:
            warnings.append("시작 막대가 합계라면 --total-first 를 쓰세요.")

    label_col = cols[0]
    if ctype == "sankey":
        names = {r[cols[0]] for r in data} | {r[cols[1]] for r in data}
    else:
        names = {r[label_col] for r in data}
    if highlight is None and ctype not in ("timeline", "sankey"):
        cand = [r for r in data if isinstance(r.get(cols[1]), (int, float)) and r.get(encoding.get("type", "")) != "total"]
        if cand:
            highlight = max(cand, key=lambda r: abs(r[cols[1]]))[label_col]
            warnings.append("강조 항목을 값이 가장 큰 '%s'로 골랐습니다. 이야기하려는 항목으로 바꾸세요." % highlight)
    if highlight is not None and highlight not in names:
        warnings.append("강조할 '%s'가 데이터에 없습니다." % highlight)

    options = {"locale": locale}
    if highlight is not None:
        options["highlight"] = highlight
    if unit:
        options["unit"] = unit
    card = {"title": title or "제목을 쓰세요",
            "takeaway": takeaway or "이 데이터의 결론을 한 줄로(25자 안팎)"}
    if subtitle or unit:
        card["subtitle"] = subtitle or "단위: %s" % unit
    if takeaway and len(takeaway) > 30:
        warnings.append("요약 한 줄이 %d자입니다. 25자 안팎이 읽기 좋습니다." % len(takeaway))
    spec = {"$schema": "https://unpkg.com/ztd-charts/schema/chart-spec.schema.json",
            "type": ctype, "data": data, "encoding": encoding, "options": options, "card": card}
    return spec, warnings


def main(argv=None):
    ap = argparse.ArgumentParser(description="엑셀 표 → ztd-charts JSON spec 뼈대")
    ap.add_argument("table", help="TSV/CSV 파일 (- 이면 붙여 넣은 입력)")
    ap.add_argument("--type", required=True, help="차트 종류: " + ", ".join(sorted(CHANNELS)))
    ap.add_argument("--columns", help="쓸 열 이름을 쉼표로, 채널 순서대로 (예: 부서,달성률)")
    ap.add_argument("--highlight")
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--takeaway")
    ap.add_argument("--unit")
    ap.add_argument("--total-first", action="store_true", help="폭포: 첫 행을 시작 합계로")
    ap.add_argument("--total-last", help="폭포: 끝 합계 막대 이름(예: 당분기)")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    text = sys.stdin.read() if a.table == "-" else open(a.table, encoding="utf-8-sig").read()
    try:
        head, rows = parse_table(text)
        spec, warns = build(head, rows, a.type, a.columns.split(",") if a.columns else None, a.highlight,
                            a.title, a.subtitle, a.takeaway, a.unit, a.total_first, a.total_last)
    except ValueError as e:
        print("오류: %s" % e, file=sys.stderr)
        return 2
    js = json.dumps(spec, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(js + "\n")
        print("저장: %s" % a.out)
    else:
        print(js)
    for w in warns:
        print("주의: " + w, file=sys.stderr)
    print("다음: npx ztd-charts-cli validate %s --locale ko" % (a.out or "<파일>"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
