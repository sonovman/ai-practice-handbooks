#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec_lint.py — ztd-charts spec·HTML의 '자주 하는 실수' 점검 (표준 라이브러리만, 인터넷 불필요)

공식 검사기(npx ztd-charts-cli validate)를 대신하지 않습니다. Node가 없는 PC나 AI가 만든
HTML을 붙여 넣기 전에 빠르게 걸러 내는 보조 도구입니다. 특히 공식 검사기를 '통과'하지만
그림이 틀리는 경우(폭포 차트의 isTotal 같은 무시되는 필드)를 잡습니다.

점검
  - 차트별 encoding 채널 이름(막대·라인은 x·y, 파이·도넛은 label·value …)
  - 폭포 합계: isTotal 같은 필드는 무시됨 → encoding.type 이 가리키는 열에 "total"
  - highlight 값이 데이터에 있는지, 강조가 여러 개인지
  - card.takeaway 길이, 카드 밖에 따로 쓴 takeaway div(중복)
  - HTML: data-ztd-chart 안 JSON 문법, CDN 주소가 @main 처럼 고정되지 않았는지
실행
  python tools/spec_lint.py examples/specs/*.json dashboard.html
종료 코드: 0 문제 없음 · 1 경고 · 2 오류
"""
import glob
import json
import re
import sys

CHANNELS = {
    "pie": {"label", "value"}, "donut": {"label", "value"}, "funnel": {"label", "value"},
    "waffle": {"label", "value", "group"},
    "bar": {"x", "y", "series", "line"}, "line": {"x", "y", "series", "lower", "upper"},
    "area": {"x", "y", "series"}, "lollipop": {"x", "y"},
    "waterfall": {"label", "value", "type"},
    "timeline": {"label", "start", "end", "group", "status"},
    "sankey": {"source", "target", "value", "dimensions"},
}
REQUIRED = {
    "pie": {"label", "value"}, "donut": {"label", "value"}, "funnel": {"label", "value"},
    "bar": {"x", "y"}, "line": {"x", "y"}, "area": {"x", "y"}, "lollipop": {"x", "y"},
    "waterfall": {"label", "value"}, "timeline": {"label", "start", "end"},
}
IGNORED_TOTAL_KEYS = ("isTotal", "is_total", "total", "isSum", "subtotal")
CDN_RE = re.compile(r"cdn\.jsdelivr\.net/gh/[^\"'\s]+?@([^/\"'\s]+)/")


def lint_spec(spec, where):
    errs, warns = [], []
    if not isinstance(spec, dict):
        return ["%s: spec이 객체가 아닙니다" % where], []
    t = spec.get("type")
    enc = spec.get("encoding") or {}
    data = spec.get("data")
    opts = spec.get("options") or {}
    if not t:
        errs.append("%s: type이 없습니다" % where)
        return errs, warns
    if t in CHANNELS:
        for k in enc:
            if k not in CHANNELS[t]:
                hint = ""
                if t in ("bar", "line", "area", "lollipop") and k in ("label", "value"):
                    hint = " → %s 차트는 이름 열을 x, 값 열을 y에 씁니다" % t
                errs.append("%s: %s 차트에는 '%s' 채널이 없습니다%s" % (where, t, k, hint))
        miss = REQUIRED.get(t, set()) - set(enc)
        if miss and t != "sankey":
            errs.append("%s: 필요한 채널이 빠졌습니다: %s" % (where, ", ".join(sorted(miss))))
    else:
        warns.append("%s: '%s'는 이 도구가 모르는 종류입니다. 공식 검사기로 확인하세요" % (where, t))
    rows = data if isinstance(data, list) else []
    if t == "waterfall" and rows:
        bad = sorted({k for r in rows if isinstance(r, dict) for k in r if k in IGNORED_TOTAL_KEYS})
        if bad:
            errs.append("%s: 폭포 차트는 %s 필드를 읽지 않습니다(합계가 증감으로 쌓임). "
                        "합계 행에 \"kind\": \"total\"을 넣고 encoding.type을 \"kind\"로" % (where, ", ".join(bad)))
        if "type" not in enc:
            warns.append("%s: 폭포 차트에 encoding.type이 없어 합계 막대를 지정하지 않았습니다" % where)
    hl = opts.get("highlight")
    if isinstance(hl, list) and len(hl) > 1:
        warns.append("%s: 강조가 %d개입니다. '카드 하나에 하나'가 이 라이브러리의 원칙입니다" % (where, len(hl)))
    if isinstance(hl, str) and rows:
        vals = {str(v) for r in rows if isinstance(r, dict) for v in r.values()}
        if hl not in vals:
            warns.append("%s: 강조할 '%s'가 데이터에 없습니다" % (where, hl))
    card = spec.get("card") or {}
    tk = card.get("takeaway", "")
    if tk and len(tk) > 30:
        warns.append("%s: 요약 한 줄이 %d자입니다(한국어 25자 안팎 권장)" % (where, len(tk)))
    if not tk:
        warns.append("%s: card.takeaway(굵은 한 줄 결론)가 없습니다" % where)
    return errs, warns


def lint_html(text, where):
    errs, warns = [], []
    for m in CDN_RE.finditer(text):
        ref = m.group(1)
        if not re.fullmatch(r"[0-9a-f]{7,40}|v?\d+\.\d+\.\d+", ref):
            warns.append("%s: CDN 주소가 @%s 로 고정되지 않았습니다. 커밋 해시로 고정하거나 파일을 내려받아 같은 폴더에 두세요" % (where, ref))
    blocks = re.findall(r"<div[^>]*\bdata-ztd-chart\b[^>]*>(.*?)</div>", text, re.S)
    if "data-ztd-chart" in text and not blocks:
        warns.append("%s: data-ztd-chart 칸을 찾지 못했습니다" % where)
    for i, b in enumerate(blocks, 1):
        w = "%s#차트%d" % (where, i)
        b = b.strip()
        if not b:
            continue
        try:
            spec = json.loads(b)
        except json.JSONDecodeError as e:
            errs.append("%s: JSON 문법 오류(%s) — 화면에 빨간 오류 칸이 뜹니다" % (w, e.msg))
            continue
        e2, w2 = lint_spec(spec, w)
        errs += e2
        warns += w2
    extra = len(re.findall(r'class="takeaway"', text))
    if extra:
        warns.append("%s: 카드 밖 takeaway div가 %d개 있습니다. spec의 card.takeaway를 쓰면 차트 카드 안에 굵게 들어갑니다" % (where, extra))
    if "ztd-charts-html" in text and "<script" in text and "data-ztd-chart" not in text and "ZtdCharts.render" not in text:
        warns.append("%s: 번들은 불렀지만 차트 칸이 없습니다" % where)
    return errs, warns


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 0
    files = []
    for a in argv:
        files += sorted(glob.glob(a)) or [a]
    errs, warns = [], []
    for f in files:
        try:
            text = open(f, encoding="utf-8").read()
        except OSError as e:
            errs.append("%s: 열 수 없음(%s)" % (f, e))
            continue
        if f.lower().endswith((".html", ".htm")):
            e, w = lint_html(text, f)
        else:
            try:
                e, w = lint_spec(json.loads(text), f)
            except json.JSONDecodeError as ex:
                e, w = ["%s: JSON 문법 오류(%s)" % (f, ex.msg)], []
        errs += e
        warns += w
    for e in errs:
        print("[오류] " + e)
    for w in warns:
        print("[경고] " + w)
    print("파일 %d개 · 오류 %d · 경고 %d%s" % (len(files), len(errs), len(warns),
                                       "" if errs else " — 마지막 확인은 npx ztd-charts-cli validate · render"))
    return 2 if errs else (1 if warns else 0)


if __name__ == "__main__":
    sys.exit(main())
