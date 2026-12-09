#!/usr/bin/env python3
"""프로필 페이지 SEO·GEO 점검 — 자바스크립트를 실행하지 않는 크롤러의 눈으로 봅니다 (핸드북 51).

  python tools/profile_audit.py index.html en.html --name 이진수 --name "ChinSu Lee"
  python tools/profile_audit.py https://sonovman.github.io/CS_profile/ --report work/audit.md
  python tools/profile_audit.py index.html --strict        # 실패(❌)가 있으면 종료코드 1

점검 항목(12): html lang · title · meta description · canonical · hreflang(절대 주소·자기 참조·x-default) ·
Open Graph · noindex 여부 · JS 없이 보이는 본문 글자 수 · '불러오는 중' 같은 빈 껍데기 · h1 · 이름 노출 ·
JSON-LD(문법, ProfilePage→Person, name, @id, sameAs, image)

글자의 겉모양과 표지만 봅니다. 내용이 사실인지, 검색에 실제로 뜨는지는 사람이 확인합니다.
Python 표준 라이브러리만 씁니다.
"""
import argparse
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

PLACEHOLDER = re.compile(r"(불러오는 중|로딩 중|Loading\s*(…|\.\.\.)|Please enable JavaScript|자바스크립트를 켜)", re.I)
MIN_TEXT = 300


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.metas = []
        self.links = []
        self.ldjson = []
        self.text = []
        self.h1 = 0
        self._stack = []
        self._in_title = False
        self._ld = None
        self._in_body = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "body":
            self._in_body = True
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "h1":
            self.h1 += 1
        if tag == "script":
            self._ld = [] if a.get("type", "").lower() == "application/ld+json" else None
        if tag in ("script", "style", "noscript", "template"):
            self._stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._ld is not None:
            self.ldjson.append("".join(self._ld))
            self._ld = None
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._ld is not None:
            self._ld.append(data)
        elif self._in_body and not self._stack:
            self.text.append(data)

    def meta(self, key, attr="name"):
        for m in self.metas:
            if m.get(attr, "").lower() == key.lower():
                return m.get("content", "")
        return None

    def visible_text(self):
        return re.sub(r"\s+", " ", " ".join(self.text)).strip()


def load(src):
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "profile-audit/1.0 (+no-js)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    return Path(src).read_text(encoding="utf-8")


def _nodes(data):
    """JSON-LD에서 @type이 있는 모든 객체를 평평하게."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            if "@type" in x:
                out.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(data)
    return out


def _types(node):
    t = node.get("@type", [])
    return t if isinstance(t, list) else [t]


def audit(src, names=()):
    """(결과 목록, 요약) — 결과는 (상태, 항목, 설명). 상태: ok / warn / fail."""
    p = Page()
    p.feed(load(src))
    R = []
    add = lambda st, item, msg: R.append((st, item, msg))

    add("ok" if p.lang else "fail", "html lang", "lang={}".format(p.lang) if p.lang else "<html lang> 없음")
    tl = len(p.title.strip())
    add("ok" if 10 <= tl <= 70 else ("fail" if tl == 0 else "warn"), "title", "{}자: {}".format(tl, p.title.strip()[:70]))
    d = p.meta("description")
    if d is None:
        add("fail", "meta description", "없음")
    else:
        add("ok" if 50 <= len(d) <= 160 else "warn", "meta description", "{}자".format(len(d)))

    canon = next((l.get("href") for l in p.links if "canonical" in l.get("rel", "").lower().split()), None)
    if not canon:
        add("fail", "canonical", "없음 — 정규 주소를 알려 주지 않음")
    elif not canon.startswith("https://"):
        add("fail", "canonical", "상대 주소({}) — 전체 주소로".format(canon))
    else:
        add("ok", "canonical", canon)

    alts = [(l.get("hreflang"), l.get("href", "")) for l in p.links if l.get("hreflang")]
    if not alts:
        add("warn", "hreflang", "없음(한 언어 페이지면 괜찮음)")
    else:
        probs = []
        if any(not h.startswith("https://") for _, h in alts):
            probs.append("상대 주소 있음")
        if canon and canon not in [h for _, h in alts]:
            probs.append("자기 자신을 가리키는 항목 없음")
        if "x-default" not in [l for l, _ in alts]:
            probs.append("x-default 없음")
        serious = [x for x in probs if x != "x-default 없음"]
        add("fail" if serious else ("warn" if probs else "ok"),
            "hreflang", "; ".join(probs) if probs else "{}개, 절대 주소·자기 참조·x-default".format(len(alts)))

    og = {k: p.meta("og:" + k, "property") for k in ("title", "description", "url", "type")}
    miss = [k for k, v in og.items() if not v]
    add("ok" if not miss else "warn", "Open Graph", "모두 있음" if not miss else "없음: og:" + ", og:".join(miss))

    rb = (p.meta("robots") or "").lower()
    add("fail" if "noindex" in rb else "ok", "robots meta", rb or "지정 없음(색인 허용)")

    text = p.visible_text()
    add("ok" if len(text) >= MIN_TEXT else "fail", "JS 없이 보이는 본문",
        "{}자{}".format(len(text), "" if len(text) >= MIN_TEXT else " — AI 크롤러에게 거의 빈 페이지"))
    ph = PLACEHOLDER.search(text)
    add("fail" if ph and len(text) < MIN_TEXT * 2 else "ok", "빈 껍데기 표시", "‘{}’만 보임".format(ph.group(0)) if ph and len(text) < MIN_TEXT * 2 else "없음")
    add("ok" if p.h1 == 1 else "warn", "h1", "{}개".format(p.h1))
    for nm in names:
        inside = nm in text
        add("ok" if inside else "fail", "이름 노출: " + nm, "본문에 있음" if inside else "JS 없이 보이는 본문에 없음")

    if not p.ldjson:
        add("fail", "JSON-LD", "없음 — 인물 정보를 기계가 읽을 표지가 없음")
    else:
        nodes, bad = [], 0
        for block in p.ldjson:
            try:
                nodes += _nodes(json.loads(block))
            except ValueError:
                bad += 1
        if bad:
            add("fail", "JSON-LD 문법", "{}개 블록 해석 실패".format(bad))
        else:
            add("ok", "JSON-LD 문법", "{}개 블록, 객체 {}개".format(len(p.ldjson), len(nodes)))
        persons = [n for n in nodes if "Person" in _types(n) and n.get("name")]
        pp = [n for n in nodes if "ProfilePage" in _types(n)]
        add("ok" if pp and pp[0].get("mainEntity") else "fail", "ProfilePage", "mainEntity 있음" if pp and pp[0].get("mainEntity") else "ProfilePage 또는 mainEntity 없음")
        if not persons:
            add("fail", "Person", "name 있는 Person 없음")
        else:
            per = persons[0]
            add("ok", "Person", "name={}".format(per["name"]))
            add("ok" if per.get("@id") else "warn", "Person @id", per.get("@id") or "없음 — 언어별 페이지가 같은 사람임을 묶기 어려움")
            sa = per.get("sameAs") or []
            sa = sa if isinstance(sa, list) else [sa]
            add("ok" if len(sa) >= 2 else "warn", "sameAs", "{}개{}".format(len(sa), "" if len(sa) >= 2 else " — 다른 공신력 있는 프로필(학회·ORCID·LinkedIn 등)을 더하면 좋음"))
            add("ok" if per.get("image") else "warn", "image", "있음" if per.get("image") else "없음 — 프로필 사진 주소 권장")

    fails = sum(1 for s, _, _ in R if s == "fail")
    warns = sum(1 for s, _, _ in R if s == "warn")
    verdict = "준비됨" if not fails else "고칠 것 있음"
    return R, {"src": src, "fails": fails, "warns": warns, "oks": len(R) - fails - warns, "verdict": verdict, "text_len": len(text)}


ICON = {"ok": "✅", "warn": "⚠️", "fail": "❌"}


def to_markdown(results):
    out = ["# 프로필 SEO·GEO 점검", ""]
    for R, s in results:
        out.append("## {} — {} (❌ {} · ⚠️ {} · ✅ {})".format(s["src"], s["verdict"], s["fails"], s["warns"], s["oks"]))
        out.append("")
        out.append("| 상태 | 항목 | 내용 |")
        out.append("|---|---|---|")
        for st, item, msg in R:
            out.append("| {} | {} | {} |".format(ICON[st], item, msg.replace("|", "\\|")))
        out.append("")
    out.append("> 기계 점검은 겉모양만 봅니다. 사실 여부와 실제 검색 노출은 사람이 확인합니다.")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="프로필 페이지 SEO·GEO 점검(자바스크립트 없이 보기)")
    ap.add_argument("src", nargs="+", help="HTML 파일 또는 https:// 주소")
    ap.add_argument("--name", action="append", default=[], help="본문에 꼭 보여야 할 이름(여러 번)")
    ap.add_argument("--report", help="Markdown 보고서 저장 위치")
    ap.add_argument("--strict", action="store_true", help="❌가 하나라도 있으면 종료코드 1")
    a = ap.parse_args(argv)
    results = [audit(s, a.name) for s in a.src]
    md = to_markdown(results)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(md, encoding="utf-8")
    sys.stdout.write(md)
    return 1 if a.strict and any(s["fails"] for _, s in results) else 0


if __name__ == "__main__":
    sys.exit(main())
