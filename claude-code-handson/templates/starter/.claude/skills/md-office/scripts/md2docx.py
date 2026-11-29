#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md2docx.py — 마크다운을 Word(.docx)로 바꾸는 도구 (Python 3 표준 라이브러리만 사용)

pandoc·python-docx 없이도 보고서 초안을 Word로 넘길 수 있게 만든 최소 변환기다.
지원: 제목(#~####), 문단, 굵게(**), 기울임(*), 인라인 코드(`), 글머리표(-, *), 번호 목록(1.),
      표(| a | b |), 코드 블록(```), 인용(>), 가로줄(---), 링크([글](주소) → 글(주소))
지원 안 함: 그림, 각주, 중첩 목록의 깊은 단계(2단계까지만 들여쓰기)
PDF가 필요하면 만든 .docx를 Word에서 열어 '다른 이름으로 저장 → PDF'로 저장한다.

실행:  python tools/md2docx.py report.md            → report.docx
       python tools/md2docx.py report.md -o out.docx --font "맑은 고딕"
"""
import argparse
import datetime as _dt
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
</Relationships>"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
</Relationships>"""


def styles_xml(font):
    f = escape(font)
    def heading(n, size):
        return (f'<w:style w:type="paragraph" w:styleId="Heading{n}"><w:name w:val="heading {n}"/>'
                f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
                f'<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/><w:outlineLvl w:val="{n-1}"/></w:pPr>'
                f'<w:rPr><w:b/><w:sz w:val="{size}"/></w:rPr></w:style>')
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles xmlns:w="{W_NS}">'
            f'<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:eastAsia="{f}" w:cs="{f}"/>'
            f'<w:sz w:val="22"/><w:lang w:val="ko-KR" w:eastAsia="ko-KR"/></w:rPr></w:rPrDefault>'
            f'<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            + heading(1, 36) + heading(2, 30) + heading(3, 26) + heading(4, 24) +
            f'<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/>'
            f'<w:rPr><w:b/><w:sz w:val="44"/></w:rPr></w:style>'
            f'<w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/>'
            f'<w:pPr><w:ind w:left="567"/><w:pBdr><w:left w:val="single" w:sz="12" w:space="8" w:color="999999"/></w:pBdr></w:pPr>'
            f'<w:rPr><w:color w:val="555555"/></w:rPr></w:style>'
            f'<w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/>'
            f'<w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/></w:pPr>'
            f'<w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="{f}"/><w:sz w:val="19"/></w:rPr></w:style>'
            f'<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/>'
            f'<w:pPr><w:spacing w:after="60"/></w:pPr></w:style>'
            f'<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/>'
            f'<w:tblPr><w:tblBorders>'
            + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
                      for s in ("top", "left", "bottom", "right", "insideH", "insideV")) +
            f'</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
            f'</w:styles>')


NUMBERING = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering xmlns:w="{W_NS}">'
             '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
             '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="567" w:hanging="283"/></w:pPr></w:lvl>'
             '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="–"/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="1134" w:hanging="283"/></w:pPr></w:lvl></w:abstractNum>'
             '<w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="hybridMultilevel"/>'
             '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="567" w:hanging="340"/></w:pPr></w:lvl>'
             '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%2)"/><w:lvlJc w:val="left"/>'
             '<w:pPr><w:ind w:left="1134" w:hanging="340"/></w:pPr></w:lvl></w:abstractNum>'
             '%NUMS%</w:numbering>')


def core_xml(title):
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{escape(title)}</dc:title><dc:creator>md2docx</dc:creator>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created></cp:coreProperties>')


INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|\[[^\]]+\]\([^)]+\))")


def runs(text):
    """인라인 서식을 w:r 목록으로."""
    out = []
    for part in INLINE_RE.split(text):
        if not part:
            continue
        rpr = ""
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            part, rpr = part[2:-2], "<w:b/>"
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            part, rpr = part[1:-1], '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
        elif part.startswith("[") and "](" in part:
            m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            part = f"{m.group(1)}({m.group(2)})" if m else part
            rpr = '<w:color w:val="1F4E9A"/>'
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, rpr = part[1:-1], "<w:i/>"
        out.append(f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}'
                   f'<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(text, style=None, num=None):
    ppr = ""
    if style or num:
        ppr = "<w:pPr>"
        if style:
            ppr += f'<w:pStyle w:val="{style}"/>'
        if num:
            ppr += f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>'
        ppr += "</w:pPr>"
    return f"<w:p>{ppr}{runs(text)}</w:p>"


def code_para(line):
    return (f'<w:p><w:pPr><w:pStyle w:val="Code"/></w:pPr><w:r>'
            f'<w:t xml:space="preserve">{escape(line) if line else " "}</w:t></w:r></w:p>')


def table(rows):
    ncol = max(len(r) for r in rows)
    width = 9000 // max(ncol, 1)
    x = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="5000" w:type="pct"/></w:tblPr><w:tblGrid>']
    x += [f'<w:gridCol w:w="{width}"/>' for _ in range(ncol)]
    x.append("</w:tblGrid>")
    for i, r in enumerate(rows):
        x.append("<w:tr>")
        for c in range(ncol):
            cell = r[c] if c < len(r) else ""
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="E8E8E8"/>' if i == 0 else ""
            txt = f"**{cell}**" if i == 0 and cell and not cell.startswith("**") else cell
            x.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}</w:tcPr>'
                     f'<w:p><w:pPr><w:spacing w:after="0"/></w:pPr>{runs(txt)}</w:p></w:tc>')
        x.append("</w:tr>")
    x.append("</w:tbl><w:p/>")
    return "".join(x)


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def convert(md_text):
    """마크다운 문자열 → (document.xml 본문, numbering.xml, 제목, 통계)."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    body, nums = [], []
    stats = {"headings": 0, "paragraphs": 0, "list_items": 0, "tables": 0, "code_blocks": 0}
    title = None
    i = 0
    cur_list = None  # (kind, numId)

    def new_num(kind):
        nid = len(nums) + 1
        nums.append(f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{0 if kind == "ul" else 1}"/></w:num>')
        return nid

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        # 맨 앞 YAML 머리말(Marp 등)은 건너뜀
        if i == 0 and s == "---":
            j = i + 1
            while j < len(lines) and lines[j].strip() != "---":
                j += 1
            if j < len(lines):
                i = j + 1
                continue
        if s.startswith("```"):
            i += 1
            stats["code_blocks"] += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(code_para(lines[i].rstrip()))
                i += 1
            body.append("<w:p/>")
            i += 1
            cur_list = None
            continue
        if not s:
            cur_list = None
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            if title is None and level == 1:
                title = re.sub(r"[*`]", "", text)
            body.append(para(text, f"Heading{level}"))
            stats["headings"] += 1
            cur_list = None
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
            body.append('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="999999"/></w:pBdr></w:pPr></w:p>')
            cur_list = None
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{2,}", lines[i + 1].strip()):
            rows = [split_row(s)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            body.append(table(rows))
            stats["tables"] += 1
            cur_list = None
            continue
        if s.startswith(">"):
            body.append(para(s.lstrip(">").strip(), "Quote"))
            stats["paragraphs"] += 1
            i += 1
            continue
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", line)
        if m:
            indent = len(m.group(1).replace("\t", "    "))
            lvl = 1 if indent >= 2 else 0
            kind = "ol" if m.group(2)[0].isdigit() else "ul"
            if lvl == 0 and (cur_list is None or cur_list[0] != kind):
                cur_list = (kind, new_num(kind))
            elif cur_list is None:
                cur_list = (kind, new_num(kind))
            body.append(para(m.group(3), "ListParagraph", (cur_list[1], lvl)))
            stats["list_items"] += 1
            i += 1
            continue
        # 문단: 빈 줄이 나올 때까지 이어 붙임
        buf = [s]
        i += 1
        while i < len(lines):
            n = lines[i].strip()
            if (not n or n.startswith(("#", "```", "|", ">")) or re.match(r"^([-*+]|\d+[.)])\s+", n)
                    or re.match(r"^(-{3,}|\*{3,})$", n)):
                break
            buf.append(n)
            i += 1
        body.append(para(" ".join(buf)))
        stats["paragraphs"] += 1
        cur_list = None
    numbering = NUMBERING.replace("%NUMS%", "".join(nums))
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           f'<w:document xmlns:w="{W_NS}"><w:body>{"".join(body)}'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="1440" w:right="1304" w:bottom="1440" w:left="1304" w:header="709" w:footer="709" w:gutter="0"/>'
           '</w:sectPr></w:body></w:document>')
    return doc, numbering, title or "문서", stats


def write_docx(md_text, out_path, font="맑은 고딕"):
    doc, numbering, title, stats = convert(md_text)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles_xml(font))
        z.writestr("word/numbering.xml", numbering)
        z.writestr("docProps/core.xml", core_xml(title))
    return stats


def main(argv=None):
    p = argparse.ArgumentParser(description="마크다운 → Word(.docx), 표준 라이브러리만")
    p.add_argument("markdown")
    p.add_argument("-o", "--output")
    p.add_argument("--font", default="맑은 고딕")
    a = p.parse_args(argv)
    with open(a.markdown, "r", encoding="utf-8-sig") as f:
        text = f.read()
    out = a.output or os.path.splitext(a.markdown)[0] + ".docx"
    st = write_docx(text, out, a.font)
    print(f"만듦: {out}  (제목 {st['headings']} · 문단 {st['paragraphs']} · 목록 {st['list_items']} · 표 {st['tables']} · 코드 {st['code_blocks']})")
    print("PDF가 필요하면 Word에서 열어 '다른 이름으로 저장 → PDF'를 고르세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
