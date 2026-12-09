#!/usr/bin/env python3
"""프로필 페이지를 검색엔진·AI 검색이 읽기 좋은 정적 HTML로 굽기 (핸드북 51).

  python tools/build_profile.py                     # seo/profile.json 기준으로 굽기
  python tools/build_profile.py --config 내설정.json
  python tools/build_profile.py --check             # 구운 결과가 최신인지만 확인(낡았으면 종료코드 1)

하는 일
  1. README(.md)를 HTML로 바꿔 페이지의 <!-- seo:body:start --> ~ <!-- seo:body:end --> 사이에 넣습니다.
     자바스크립트를 실행하지 않는 AI 크롤러(GPTBot, ClaudeBot, OAI-SearchBot 등)도 본문을 읽게 됩니다.
  2. <!-- seo:head:start --> ~ <!-- seo:head:end --> 사이에 설명·정규 주소(canonical)·언어 대체(hreflang)·
     Open Graph·소유 확인 메타·JSON-LD(ProfilePage + Person + 논문)를 넣습니다.
  3. sitemap.xml(언어 대체 포함)을 씁니다.

Python 표준 라이브러리만 씁니다. Markdown은 프로필 README에 흔한 문법(제목·문단·굵게·기울임·링크·
표·목록·인용·가로줄·HTML 블록)만 지원합니다.
"""
import argparse
import copy
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "seo" / "profile.json"

HEAD_START, HEAD_END = "<!-- seo:head:start -->", "<!-- seo:head:end -->"
BODY_START, BODY_END = "<!-- seo:body:start -->", "<!-- seo:body:end -->"


# ───────────────────────── Markdown → HTML (작은 변환기) ─────────────────────────

def _inline(text):
    """한 줄 안의 Markdown을 HTML로. 원래 들어 있는 HTML 태그(<sub> 등)는 살립니다."""
    keep = []

    def stash(s):
        keep.append(s)
        return "\x00{}\x00".format(len(keep) - 1)

    text = re.sub(r"`([^`]+)`", lambda m: stash("<code>" + html.escape(m.group(1), quote=False) + "</code>"), text)
    text = re.sub(r"</?[A-Za-z][A-Za-z0-9]*(?:\s[^<>]*)?>", lambda m: stash(m.group(0)), text)
    text = html.escape(text, quote=False)

    def link(m):
        label, href = m.group(1), html.unescape(m.group(2))
        return stash('<a href="{}">'.format(html.escape(href, quote=True))) + label + stash("</a>")

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], text)


def _split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _is_sep(line):
    cells = _split_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def _table(lines):
    head = _split_row(lines[0])
    out = ["<table>", "<thead>", "<tr>" + "".join("<th>{}</th>".format(_inline(c)) for c in head) + "</tr>", "</thead>"]
    body = lines[2:]
    if body:
        out.append("<tbody>")
        for ln in body:
            cells = _split_row(ln)
            cells += [""] * (len(head) - len(cells))
            out.append("<tr>" + "".join("<td>{}</td>".format(_inline(c)) for c in cells[:len(head)]) + "</tr>")
        out.append("</tbody>")
    out.append("</table>")
    return "\n".join(out)


LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def _list(lines):
    ordered = bool(re.match(r"\s*\d", lines[0]))
    items = []
    for ln in lines:
        m = LIST_RE.match(ln)
        if m and len(m.group(1)) < 2:
            items.append([m.group(3)])
        elif items:
            items[-1].append(ln.strip())
    tag = "ol" if ordered else "ul"
    return "<{0}>\n{1}\n</{0}>".format(tag, "\n".join("<li>{}</li>".format(_inline("\n".join(it))) for it in items))


def markdown_to_html(md):
    lines = md.replace("\r\n", "\n").split("\n")
    out, i, n = [], 0, len(lines)
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("<") and re.match(r"</?[A-Za-z]", s) and not re.match(r"<(sub|sup|b|i|em|strong|a|code|span|br)\b", s):
            block = []
            while i < n and lines[i].strip():
                block.append(lines[i])
                i += 1
            out.append("\n".join(block))
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", s)
        if m:
            lv = len(m.group(1))
            out.append("<h{0}>{1}</h{0}>".format(lv, _inline(m.group(2))))
            i += 1
            continue
        if re.fullmatch(r"(-\s*){3,}|(\*\s*){3,}|(_\s*){3,}", s):
            out.append("<hr>")
            i += 1
            continue
        if s.startswith(">"):
            block = []
            while i < n and lines[i].strip().startswith(">"):
                block.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>\n{}\n</blockquote>".format(markdown_to_html("\n".join(block))))
            continue
        if "|" in s and i + 1 < n and _is_sep(lines[i + 1]):
            block = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                block.append(lines[i])
                i += 1
            out.append(_table(block))
            continue
        if LIST_RE.match(line):
            block = []
            while i < n and lines[i].strip():
                if not LIST_RE.match(lines[i]) and not lines[i].startswith((" ", "\t")) and block:
                    break
                block.append(lines[i])
                i += 1
            out.append(_list(block))
            continue
        para = []
        while i < n and lines[i].strip():
            t = lines[i].strip()
            if para and (t.startswith(("#", ">")) or LIST_RE.match(lines[i]) or re.fullmatch(r"(-\s*){3,}", t)):
                break
            para.append(t)
            i += 1
        out.append("<p>{}</p>".format(_inline("\n".join(para))))
    return "\n".join(out)


# ───────────────────────── 웹페이지용 후처리 (site.js와 같은 규칙) ─────────────────────────

def slugify(text, seen):
    """GitHub과 같은 방식의 제목 앵커."""
    t = re.sub(r"<[^>]+>", "", text)
    t = html.unescape(t).strip().lower()
    keep = []
    for ch in t:
        cat = unicodedata.category(ch)
        if ch in "- " or cat[0] in "LMN" or cat == "Pc":
            keep.append(ch)
    s = "".join(keep).replace(" ", "-")
    if s in seen:
        seen[s] += 1
        s = "{}-{}".format(s, seen[s])
    else:
        seen[s] = 0
    return s


def postprocess(body, page, site):
    # README 맨 위 '웹페이지 주소' 안내(사이트 주소가 든 첫 인용)는 웹에서 뺍니다.
    m = re.search(r"<blockquote>.*?</blockquote>", body, re.S)
    if m and site in m.group(0):
        body = body[:m.start()] + body[m.end():]
    seen = {}
    body = re.sub(r"<h([1-4])>(.*?)</h\1>",
                  lambda mm: '<h{0} id="{1}">{2}</h{0}>'.format(mm.group(1), html.escape(slugify(mm.group(2), seen), quote=True), mm.group(2)),
                  body, flags=re.S)
    link_map = page.get("link_map", {})

    def fix(mm):
        href = html.unescape(mm.group(1))
        if href in link_map:
            href = link_map[href]
        elif href.startswith(site):
            href = href[len(site):] or "./"
        elif re.match(r"https?:", href):
            return '<a href="{}" target="_blank" rel="noopener">'.format(html.escape(href, quote=True))
        return '<a href="{}">'.format(html.escape(href, quote=True))

    body = re.sub(r'<a href="([^"]*)">', fix, body)
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return body


# ───────────────────────── 머리말(head)과 JSON-LD ─────────────────────────

def merged_person(cfg, lang):
    p = copy.deepcopy(cfg["person"].get("common", {}))
    p.update(copy.deepcopy(cfg["person"].get(lang, {})))
    return p


def jsonld(cfg, page):
    site = cfg["site"]
    pid = site + "#person"
    person = {"@type": "Person", "@id": pid}
    person.update(merged_person(cfg, page["lang"]))
    person.setdefault("url", cfg["pages"][0]["url"])
    person["mainEntityOfPage"] = {"@id": page["url"] + "#profilepage"}
    profile = {
        "@type": "ProfilePage",
        "@id": page["url"] + "#profilepage",
        "url": page["url"],
        "name": page["title"],
        "inLanguage": page["lang"],
        "mainEntity": {"@id": pid},
    }
    for k in ("dateCreated", "dateModified"):
        if cfg.get(k):
            profile[k] = cfg[k]
    graph = [profile, person]
    for w in cfg.get("works", []):
        node = {"@type": w.get("type", "ScholarlyArticle")}
        node.update({k: v for k, v in w.items() if k != "type"})
        node["author"] = [{"@id": pid} if a == "@self" else {"@type": "Person", "name": a} for a in w.get("author", ["@self"])]
        graph.append(node)
    data = {"@context": "https://schema.org", "@graph": graph}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    return text.replace("</", "<\\/")


def head_block(cfg, page):
    e = lambda s: html.escape(s, quote=True)
    out = [HEAD_START,
           '<meta name="description" content="{}">'.format(e(page["description"])),
           '<meta name="author" content="{}">'.format(e(merged_person(cfg, page["lang"])["name"])),
           '<link rel="canonical" href="{}">'.format(e(page["url"]))]
    for p in cfg["pages"]:
        out.append('<link rel="alternate" hreflang="{}" href="{}">'.format(e(p["lang"]), e(p["url"])))
    xd = next((p for p in cfg["pages"] if p["lang"] == cfg.get("x_default")), cfg["pages"][0])
    out.append('<link rel="alternate" hreflang="x-default" href="{}">'.format(e(xd["url"])))
    out += ['<meta property="og:type" content="profile">',
            '<meta property="og:title" content="{}">'.format(e(page.get("og_title", page["title"]))),
            '<meta property="og:description" content="{}">'.format(e(page.get("og_description", page["description"]))),
            '<meta property="og:url" content="{}">'.format(e(page["url"])),
            '<meta property="og:site_name" content="{}">'.format(e(page.get("og_title", page["title"]))),
            '<meta property="og:locale" content="{}">'.format(e(page["locale"]))]
    for p in cfg["pages"]:
        if p is not page:
            out.append('<meta property="og:locale:alternate" content="{}">'.format(e(p["locale"])))
    img = merged_person(cfg, page["lang"]).get("image")
    if img:
        out.append('<meta property="og:image" content="{}">'.format(e(img)))
    out.append('<meta name="twitter:card" content="{}">'.format("summary_large_image" if img else "summary"))
    ver = cfg.get("verification", {})
    if ver.get("google"):
        out.append('<meta name="google-site-verification" content="{}">'.format(e(ver["google"])))
    if ver.get("bing"):
        out.append('<meta name="msvalidate.01" content="{}">'.format(e(ver["bing"])))
    if ver.get("naver"):
        out.append('<meta name="naver-site-verification" content="{}">'.format(e(ver["naver"])))
    out.append('<script type="application/ld+json">\n{}\n</script>'.format(jsonld(cfg, page)))
    out.append(HEAD_END)
    return "\n".join(out)


# ───────────────────────── 끼워 넣기와 사이트맵 ─────────────────────────

def replace_between(text, start, end, new_block, where):
    a, b = text.find(start), text.find(end)
    if a == -1 or b == -1 or b < a:
        raise ValueError("{}에 표지 {} ~ {} 가 없습니다".format(where, start, end))
    return text[:a] + new_block + text[b + len(end):]


def render_page(cfg, page, root):
    target = root / page["file"]
    text = target.read_text(encoding="utf-8")
    md = (root / page["source"]).read_text(encoding="utf-8")
    body = postprocess(markdown_to_html(md), page, cfg["site"])
    text = replace_between(text, HEAD_START, HEAD_END, head_block(cfg, page), page["file"])
    text = replace_between(text, BODY_START, BODY_END, BODY_START + "\n" + body + "\n" + BODY_END, page["file"])
    text = re.sub(r"<title>.*?</title>", "<title>{}</title>".format(html.escape(page["title"], quote=False)), text, count=1, flags=re.S)
    return target, text


def sitemap(cfg):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    xd = next((p for p in cfg["pages"] if p["lang"] == cfg.get("x_default")), cfg["pages"][0])
    for page in cfg["pages"]:
        lines.append("  <url>")
        lines.append("    <loc>{}</loc>".format(html.escape(page["url"])))
        if cfg.get("dateModified"):
            lines.append("    <lastmod>{}</lastmod>".format(cfg["dateModified"]))
        for p in cfg["pages"]:
            lines.append('    <xhtml:link rel="alternate" hreflang="{}" href="{}"/>'.format(p["lang"], html.escape(p["url"])))
        lines.append('    <xhtml:link rel="alternate" hreflang="x-default" href="{}"/>'.format(html.escape(xd["url"])))
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def validate_config(cfg):
    errs = []
    site = cfg.get("site", "")
    if not re.match(r"https://[^/]+/.*/$|https://[^/]+/$", site):
        errs.append("site는 https:// 로 시작하고 / 로 끝나는 전체 주소여야 합니다")
    if not cfg.get("pages"):
        errs.append("pages가 비어 있습니다")
    for p in cfg.get("pages", []):
        for k in ("lang", "file", "source", "url", "title", "description", "locale"):
            if not p.get(k):
                errs.append("pages[{}]에 {} 없음".format(p.get("lang", "?"), k))
        if p.get("url") and not p["url"].startswith(site):
            errs.append("{} 주소가 site 아래가 아닙니다".format(p.get("url")))
        if len(p.get("description", "")) > 160:
            errs.append("{} description {}자 > 160자(검색 결과에서 잘림)".format(p.get("lang"), len(p["description"])))
    for lang in [p.get("lang") for p in cfg.get("pages", [])]:
        if not merged_person(cfg, lang).get("name"):
            errs.append("person.{} 에 name 없음".format(lang))
    for k in ("dateCreated", "dateModified"):
        if cfg.get(k) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}(T[\d:+\-Z.]+)?", cfg[k]):
            errs.append("{}는 YYYY-MM-DD 형식".format(k))
    return errs


def build(config_path, root=None, check=False, out=sys.stdout):
    config_path = Path(config_path)
    root = Path(root) if root else config_path.resolve().parent.parent
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    errs = validate_config(cfg)
    if errs:
        raise SystemExit("설정 점검 실패:\n- " + "\n- ".join(errs))
    results = []
    for page in cfg["pages"]:
        results.append(render_page(cfg, page, root))
    results.append((root / cfg.get("sitemap", "sitemap.xml"), sitemap(cfg)))
    stale = []
    for path, text in results:
        old = path.read_text(encoding="utf-8") if path.exists() else None
        if old != text:
            stale.append(path.relative_to(root).as_posix())
            if not check:
                path.write_text(text, encoding="utf-8", newline="\n")
    if check:
        out.write("최신입니다\n" if not stale else "다시 구워야 합니다: {}\n".format(", ".join(stale)))
    else:
        out.write("바꾼 파일: {}\n".format(", ".join(stale) if stale else "없음(이미 최신)"))
    return stale


def main(argv=None):
    ap = argparse.ArgumentParser(description="프로필 페이지 정적 굽기 + JSON-LD + 사이트맵")
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--root", help="페이지 파일들이 있는 폴더(기본: 설정 파일의 상위 폴더의 상위)")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 최신 여부만 확인")
    a = ap.parse_args(argv)
    stale = build(a.config, a.root, a.check)
    return 1 if (a.check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
