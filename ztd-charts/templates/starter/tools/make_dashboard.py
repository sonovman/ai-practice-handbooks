#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_dashboard.py — spec(JSON) 여러 개를 HTML 대시보드 한 장으로 (표준 라이브러리만)

React·빌드 없이 브라우저에서 여는 파일을 만듭니다. 차트는 ztd-charts-html 번들이 그립니다.
번들은 '같은 폴더의 파일'을 기본으로 씁니다(사내망·오프라인에서도 열리고, 남의 서버가 바뀌어도 그대로).

번들 받기 (한 번, 커밋 해시로 고정):
  https://cdn.jsdelivr.net/gh/stanlee7/ztd-charts-html@7b84d76d6c2d8d63ccb599599372164e11e7c136/dist/ztd-charts-html.js
  → 다운로드해 dashboard.html 과 같은 폴더에 ztd-charts-html.js 로 저장

실행:
  python tools/make_dashboard.py examples/specs/*.json --title "4분기 실적" --out work/dashboard.html
  python tools/make_dashboard.py work/*.json --bundle https://cdn.jsdelivr.net/gh/stanlee7/ztd-charts-html@7b84d76d6c2d8d63ccb599599372164e11e7c136/dist/ztd-charts-html.js
"""
import argparse
import glob
import html
import json
import os
import sys

PINNED_CDN = "https://cdn.jsdelivr.net/gh/stanlee7/ztd-charts-html@7b84d76d6c2d8d63ccb599599372164e11e7c136/dist/ztd-charts-html.js"

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 28px 16px; background: #f6f7f9; color: #111;
         font-family: Pretendard, "Malgun Gothic", "Apple SD Gothic Neo", system-ui, sans-serif; }}
  header {{ max-width: 1120px; margin: 0 auto 18px; }}
  header h1 {{ font-size: 22px; margin: 0 0 4px; }}
  header p {{ margin: 0; color: #5a5a5a; font-size: 14px; }}
  .grid {{ max-width: 1120px; margin: 0 auto; display: grid; gap: 16px;
          grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr)); }}
  .grid > div {{ min-width: 0; }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <p>{subtitle}</p>
</header>
<main class="grid">
{cards}
</main>
<!-- ztd-charts-html (MIT) — 같은 폴더의 파일. 받는 곳: {pinned} -->
<script src="{bundle}"></script>
</body>
</html>
"""


def card_html(spec, name):
    body = json.dumps(spec, ensure_ascii=False, indent=2)
    return ('<!-- %s -->\n<div data-ztd-chart>\n%s\n</div>' % (html.escape(name), html.escape(body, quote=False)))


def build(paths, title, subtitle, bundle):
    cards = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            spec = json.load(f)
        cards.append(card_html(spec, os.path.basename(p)))
    if not cards:
        raise ValueError("spec 파일이 없습니다.")
    return PAGE.format(title=html.escape(title), subtitle=html.escape(subtitle),
                       cards="\n".join(cards), bundle=html.escape(bundle), pinned=PINNED_CDN)


def main(argv=None):
    ap = argparse.ArgumentParser(description="spec 여러 개 → HTML 대시보드")
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--title", default="업무 대시보드")
    ap.add_argument("--subtitle", default="ztd-charts-html로 그린 정적 보고서 · 숫자는 원본 표와 대조하세요")
    ap.add_argument("--bundle", default="ztd-charts-html.js", help="번들 경로(기본: 같은 폴더 파일)")
    ap.add_argument("--out", default="work/dashboard.html")
    a = ap.parse_args(argv)
    paths = []
    for s in a.specs:
        paths += sorted(glob.glob(s)) or [s]
    try:
        page = build(paths, a.title, a.subtitle, a.bundle)
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print("오류: %s" % e, file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(page)
    print("저장: %s (차트 %d개)" % (a.out, len(paths)))
    if a.bundle == "ztd-charts-html.js" and not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(a.out)), a.bundle)):
        print("주의: %s 옆에 ztd-charts-html.js 가 없습니다. 아래 주소에서 받아 같은 폴더에 두세요.\n  %s"
              % (a.out, PINNED_CDN), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
