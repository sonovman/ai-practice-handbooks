#!/usr/bin/env python3
"""키트 도구 시험 (핸드북 51).  python tools/test_tools.py"""
import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_profile as bp  # noqa: E402
import build_upload as bu  # noqa: E402
import profile_audit as pa  # noqa: E402

SITE = "https://example.github.io/me/"

README_KO = """<div align="center">

# 홍길동 · Gildong Hong

변리사

**한국어** · [English](README.en.md)

</div>

---

> **웹페이지 주소**
> - 국문: [example.github.io/me](https://example.github.io/me/)

**홍길동(Gildong Hong)은 대한민국 변리사이다.**

여러 줄로 쓴 문단
둘째 줄도 같은 문단이다.

## 1. 프로필

| 항목 | 내용 |
|---|---|
| 성명 | 홍길동 (Gildong Hong) |
| 자격 | 변리사 |

- **첫째 항목**
  이어지는 설명
- 둘째 항목 [외부](https://doi.org/10.1/x)

1. [프로필](#1-프로필)
2. [메시지](https://example.github.io/me/contact/)

## 1. 프로필

<sub>최종 수정 2026년 12월</sub>
""" + ("본문 문장입니다. " * 30) + "\n"

PAGE_HTML = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>old</title>
<!-- seo:head:start -->
<!-- seo:head:end -->
</head>
<body>
<article id="content">
<!-- seo:body:start -->
<p class="loading">불러오는 중…</p>
<!-- seo:body:end -->
</article>
</body>
</html>
"""


def make_cfg():
    return {
        "site": SITE,
        "dateCreated": "2026-12-01",
        "dateModified": "2026-12-10",
        "x_default": "en",
        "verification": {"google": "tok-g", "bing": "", "naver": "tok-n"},
        "pages": [
            {"lang": "ko", "locale": "ko_KR", "file": "index.html", "source": "README.md", "url": SITE,
             "title": "홍길동 · Gildong Hong | 변리사", "description": "대한민국 변리사 홍길동(Gildong Hong)의 프로필. 특허 전략과 소송, 라이선싱을 다룹니다.",
             "link_map": {"README.en.md": "en.html"}},
            {"lang": "en", "locale": "en_US", "file": "en.html", "source": "README.en.md", "url": SITE + "en.html",
             "title": "Gildong Hong | Patent Attorney", "description": "Profile of Gildong Hong, a Korean patent attorney working on patent strategy, litigation, and licensing.",
             "link_map": {"README.md": "./"}},
        ],
        "person": {
            "common": {"sameAs": ["https://github.com/example"]},
            "ko": {"name": "홍길동", "alternateName": ["Gildong Hong"]},
            "en": {"name": "Gildong Hong", "alternateName": ["홍길동"]},
        },
        "works": [{"name": "논문 </script> 제목", "datePublished": "2020", "url": "https://doi.org/10.1/x", "author": ["@self", "김공저"]}],
    }


class Workspace:
    def __enter__(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "seo").mkdir()
        (self.dir / "README.md").write_text(README_KO, encoding="utf-8")
        (self.dir / "README.en.md").write_text(README_KO.replace("홍길동", "Gildong").replace("프로필", "Profile"), encoding="utf-8")
        (self.dir / "index.html").write_text(PAGE_HTML.format(lang="ko"), encoding="utf-8")
        (self.dir / "en.html").write_text(PAGE_HTML.format(lang="en"), encoding="utf-8")
        self.cfg = self.dir / "seo" / "profile.json"
        self.cfg.write_text(json.dumps(make_cfg(), ensure_ascii=False), encoding="utf-8")
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.dir)


class TestMarkdown(unittest.TestCase):
    def test_heading_paragraph_join(self):
        h = bp.markdown_to_html("# 제목\n\n첫 줄\n둘째 줄\n")
        self.assertIn("<h1>제목</h1>", h)
        self.assertIn("<p>첫 줄\n둘째 줄</p>", h)

    def test_table(self):
        h = bp.markdown_to_html("| a | b |\n|---|---|\n| 1 | **2** |\n")
        self.assertIn("<th>a</th>", h)
        self.assertIn("<td><strong>2</strong></td>", h)

    def test_list_continuation(self):
        h = bp.markdown_to_html("- **굵게**\n  이어짐\n- 둘\n")
        self.assertEqual(h.count("<li>"), 2)
        self.assertIn("<strong>굵게</strong>\n이어짐", h)

    def test_ordered_and_link_escape(self):
        h = bp.markdown_to_html("1. [a&b](https://x.y/?q=1&r=2)\n")
        self.assertIn("<ol>", h)
        self.assertIn('href="https://x.y/?q=1&amp;r=2"', h)
        self.assertIn(">a&amp;b</a>", h)

    def test_html_block_and_inline_html_kept(self):
        h = bp.markdown_to_html('<div align="center">\n\n# T\n\n</div>\n\n<sub>작게</sub> 글 < 비교\n')
        self.assertIn('<div align="center">', h)
        self.assertIn("<sub>작게</sub>", h)
        self.assertIn("글 &lt; 비교", h)

    def test_blockquote_nested_list(self):
        h = bp.markdown_to_html("> **주소**\n> - 하나\n")
        self.assertIn("<blockquote>", h)
        self.assertIn("<li>하나</li>", h)

    def test_hr_and_italic(self):
        h = bp.markdown_to_html("앞 *기울임* 뒤\n\n---\n")
        self.assertIn("<em>기울임</em>", h)
        self.assertIn("<hr>", h)


class TestPostprocess(unittest.TestCase):
    def test_slug_korean_and_duplicate(self):
        seen = {}
        self.assertEqual(bp.slugify("1. 프로필", seen), "1-프로필")
        self.assertEqual(bp.slugify("1. 프로필", seen), "1-프로필-1")
        self.assertEqual(bp.slugify("메시지 남기기 · Leave a message", {}), "메시지-남기기--leave-a-message")

    def test_links_and_blockquote(self):
        page = {"link_map": {"README.en.md": "en.html"}}
        body = bp.postprocess(bp.markdown_to_html(README_KO), page, SITE)
        self.assertNotIn("<blockquote>", body)
        self.assertIn('href="en.html"', body)
        self.assertIn('href="contact/"', body)
        self.assertIn('href="https://doi.org/10.1/x" target="_blank" rel="noopener"', body)
        self.assertIn('<div class="table-wrap"><table>', body)
        self.assertIn('id="1-프로필"', body)


class TestBuild(unittest.TestCase):
    def test_build_writes_and_check(self):
        with Workspace() as w:
            out = io.StringIO()
            stale = bp.build(w.cfg, check=True, out=out)
            self.assertEqual(sorted(stale), ["en.html", "index.html", "sitemap.xml"])
            bp.build(w.cfg, out=out)
            self.assertEqual(bp.build(w.cfg, check=True, out=out), [])
            ko = (w.dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("<title>홍길동 · Gildong Hong | 변리사</title>", ko)
            self.assertIn('<link rel="canonical" href="{}">'.format(SITE), ko)
            self.assertIn('hreflang="x-default" href="{}en.html"'.format(SITE), ko)
            self.assertIn('google-site-verification" content="tok-g"', ko)
            self.assertNotIn("msvalidate.01", ko)
            self.assertNotIn("불러오는 중", ko)
            self.assertIn("<\\/script>", ko)
            self.assertEqual(ko.count("<!-- seo:head:start -->"), 1)

    def test_rebuild_is_idempotent_after_readme_change(self):
        with Workspace() as w:
            bp.build(w.cfg, out=io.StringIO())
            (w.dir / "README.md").write_text(README_KO + "\n새 문단\n", encoding="utf-8")
            self.assertEqual(bp.build(w.cfg, check=True, out=io.StringIO()), ["index.html"])
            bp.build(w.cfg, out=io.StringIO())
            self.assertIn("새 문단", (w.dir / "index.html").read_text(encoding="utf-8"))

    def test_jsonld_graph(self):
        cfg = make_cfg()
        data = json.loads(bp.jsonld(cfg, cfg["pages"][1]).replace("<\\/", "</"))
        types = [n["@type"] for n in data["@graph"]]
        self.assertEqual(types, ["ProfilePage", "Person", "ScholarlyArticle"])
        pp, person, art = data["@graph"]
        self.assertEqual(pp["mainEntity"]["@id"], SITE + "#person")
        self.assertEqual(person["@id"], SITE + "#person")
        self.assertEqual(person["name"], "Gildong Hong")
        self.assertEqual(person["sameAs"], ["https://github.com/example"])
        self.assertEqual(art["author"][0], {"@id": SITE + "#person"})
        self.assertEqual(art["author"][1]["name"], "김공저")

    def test_sitemap(self):
        sm = bp.sitemap(make_cfg())
        self.assertEqual(sm.count("<url>"), 2)
        self.assertEqual(sm.count('hreflang="x-default"'), 2)
        self.assertIn("<lastmod>2026-12-10</lastmod>", sm)

    def test_validate_config(self):
        cfg = make_cfg()
        cfg["site"] = "http://x/me"
        cfg["pages"][0]["description"] = "가" * 161
        cfg["pages"][1]["url"] = "https://other/"
        cfg["dateModified"] = "2026/12/10"
        errs = " ".join(bp.validate_config(cfg))
        for word in ("site", "161자", "site 아래", "dateModified"):
            self.assertIn(word, errs)

    def test_missing_markers(self):
        with Workspace() as w:
            (w.dir / "en.html").write_text("<html><head></head><body></body></html>", encoding="utf-8")
            with self.assertRaises(ValueError):
                bp.build(w.cfg, out=io.StringIO())


class TestAudit(unittest.TestCase):
    def audit_html(self, html_text, names=()):
        d = Path(tempfile.mkdtemp())
        try:
            f = d / "p.html"
            f.write_text(html_text, encoding="utf-8")
            return pa.audit(str(f), names)
        finally:
            shutil.rmtree(d)

    def status(self, R, item):
        return next(s for s, i, _ in R if i == item)

    def test_js_shell_fails(self):
        R, s = self.audit_html(PAGE_HTML.format(lang="ko"), ["홍길동"])
        self.assertEqual(self.status(R, "JS 없이 보이는 본문"), "fail")
        self.assertEqual(self.status(R, "빈 껍데기 표시"), "fail")
        self.assertEqual(self.status(R, "JSON-LD"), "fail")
        self.assertEqual(self.status(R, "canonical"), "fail")
        self.assertEqual(self.status(R, "이름 노출: 홍길동"), "fail")
        self.assertEqual(s["verdict"], "고칠 것 있음")

    def test_built_page_passes(self):
        with Workspace() as w:
            bp.build(w.cfg, out=io.StringIO())
            R, s = pa.audit(str(w.dir / "index.html"), ["홍길동"])
            self.assertEqual(s["fails"], 0, R)
            self.assertEqual(self.status(R, "hreflang"), "ok")
            self.assertEqual(self.status(R, "sameAs"), "warn")
            self.assertEqual(self.status(R, "image"), "warn")

    def test_relative_hreflang_and_noindex(self):
        html_text = ('<html lang="ko"><head><title>홍길동 프로필 페이지</title><meta name="robots" content="noindex">'
                     '<link rel="canonical" href="https://x/a/"><link rel="alternate" hreflang="en" href="en.html"></head>'
                     '<body><h1>홍길동</h1><p>' + "가" * 400 + "</p></body></html>")
        R, _ = self.audit_html(html_text)
        self.assertEqual(self.status(R, "hreflang"), "fail")
        self.assertEqual(self.status(R, "robots meta"), "fail")

    def test_bad_jsonld(self):
        html_text = '<html lang="ko"><head><script type="application/ld+json">{bad</script></head><body>x</body></html>'
        R, _ = self.audit_html(html_text)
        self.assertEqual(self.status(R, "JSON-LD 문법"), "fail")

    def test_script_text_not_counted(self):
        html_text = '<html lang="ko"><body><script>' + "var a=1;" * 200 + "</script><p>짧음</p></body></html>"
        R, s = self.audit_html(html_text)
        self.assertEqual(s["text_len"], 2)

    def test_report_and_strict_exit(self):
        d = Path(tempfile.mkdtemp())
        try:
            f = d / "p.html"
            f.write_text(PAGE_HTML.format(lang="ko"), encoding="utf-8")
            rep = d / "r.md"
            old = sys.stdout
            sys.stdout = io.StringIO()
            try:
                code = pa.main([str(f), "--report", str(rep), "--strict"])
            finally:
                sys.stdout = old
            self.assertEqual(code, 1)
            self.assertIn("| ❌ |", rep.read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(d)


class TestUpload(unittest.TestCase):
    def test_bundles(self):
        root = HERE.parent
        d = Path(tempfile.mkdtemp())
        try:
            made = bu.build(root, d)
            self.assertEqual(made, ["profile-geo.zip", "profile-geo-flat.zip", "profile-geo/"])
            with zipfile.ZipFile(d / "profile-geo.zip") as z:
                names = z.namelist()
            self.assertIn("profile-geo/SKILL.md", names)
            self.assertIn("profile-geo/scripts/build_profile.py", names)
            self.assertIn("profile-geo/references/profile.example.json", names)
            with zipfile.ZipFile(d / "profile-geo-flat.zip") as z:
                self.assertIn("SKILL.md", z.namelist())
        finally:
            shutil.rmtree(d)

    def test_skill_lint(self):
        self.assertEqual(bu.lint_skill(HERE.parent / ".agents" / "skills" / "profile-geo" / "SKILL.md"), [])

    def test_example_config_valid(self):
        cfg = json.loads((HERE.parent / "seo" / "profile.example.json").read_text(encoding="utf-8"))
        self.assertEqual(bp.validate_config(cfg), [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
