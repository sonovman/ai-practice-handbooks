#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""source_gate.py — Gemini Notebook(구 NotebookLM)에 올리기 전 소스 목록 점검 (표준 라이브러리만)

하는 일
  1) 소스 종류 판별: 웹 주소 · 유튜브 · 특허 공보번호 · 파일 · 텍스트
  2) 공식 규칙 점검: HTTPS 공개 페이지, Google Drive/Docs 주소 불가, 지원 파일 형식,
     파일 200MiB · 텍스트 1MB · 50만 단어 한도
  3) 비밀 표지 검사: 텍스트·마크다운·CSV·DOCX·PPTX 본문과 파일 이름에서
     '대외비', '영업비밀', '미공개', 'CONFIDENTIAL' 같은 표지를 찾으면 [실패]
  4) 공보번호(예: US11234567B2, KR102345678B1)는 Google Patents 주소로 바꿈
  5) 중복 제거 후 계획(JSON)과 점검표(Markdown)를 씀

입력 (둘 중 하나)
  - 한 줄에 하나: 주소, 공보번호, 파일 경로, 또는 'text: 내용'
  - CSV: 머리줄에 value 열 필수, kind·title 열 선택 (kind: web|youtube|patent|file|text)

실행
  python tools/source_gate.py inbox/sources.txt --plan work/plan.json --report work/gate-report.md
종료 코드: 0 정상 · 1 경고 있음 · 2 실패 있음 (실패 항목은 계획에서 'skip'으로 표시)
"""
import argparse
import csv
import ipaddress
import json
import os
import re
import sys
import zipfile
from urllib.parse import urlparse, parse_qs

# 공식 문서(developers.google.com/notebook/docs/sources, 2026-11 확인) 기준
MAX_FILE_BYTES = 209_715_200          # 200 MiB
MAX_TEXT_BYTES = 1_000_000            # 1 MB
MAX_WORDS = 500_000
SUPPORTED_EXT = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".epub": "application/epub+zip",
    ".rtf": "application/rtf",
    ".hwp": "application/x-hwp",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
    ".3gp": "video/3gpp", ".3g2": "video/3gpp2",
}
CONVERT_HINT = {
    ".hwpx": "HWPX는 공식 지원 목록에 없습니다. 한글에서 PDF나 HWP로 저장해 올리세요.",
    ".xlsx": "엑셀은 지원 목록에 없습니다. CSV로 저장하거나 필요한 표를 텍스트로 옮기세요.",
    ".xls": "엑셀은 지원 목록에 없습니다. CSV로 저장하세요.",
    ".doc": "옛 Word(.doc)는 지원 목록에 없습니다. DOCX나 PDF로 저장하세요.",
    ".ppt": "옛 PowerPoint(.ppt)는 지원 목록에 없습니다. PPTX나 PDF로 저장하세요.",
    ".mp4": "MP4 동영상은 업로드 지원 목록에 없습니다. 유튜브(자막) 주소나 음성(MP3)으로 바꾸세요.",
    ".zip": "압축 파일은 올릴 수 없습니다. 풀어서 하나씩 올리세요.",
}
BLOCKED_HOSTS = ("drive.google.com", "docs.google.com")
YOUTUBE_HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be")

# 비밀 표지 — 지식재산팀에서 흔히 쓰는 표현. 필요하면 --keywords 파일로 추가
SECRET_MARKERS = [
    "대외비", "사내한", "사외비", "영업비밀", "기밀", "비밀유지", "극비", "외부 반출 금지", "반출금지",
    "미공개", "출원 전", "출원전", "발명신고서", "직무발명 신고", "변리사 의견서", "감정서 초안",
    "소송 전략", "합의 조건", "라이선스 조건",
    "confidential", "strictly confidential", "internal only", "trade secret",
    "attorney-client", "privileged", "do not distribute", "nda",
]

PATENT_RE = re.compile(r"^(US|KR|EP|JP|CN|WO|DE|FR|GB|TW)[\s\-]?(\d[\d\s\-,/]{4,})([A-Z]\d?)?$", re.I)


def normalize_patent(raw):
    s = raw.strip().upper().replace(" ", "")
    m = PATENT_RE.match(s)
    if not m:
        return None
    cc, num, kind = m.group(1), re.sub(r"[\s\-,/]", "", m.group(2)), (m.group(3) or "")
    return cc + num + kind


def patent_url(number):
    return "https://patents.google.com/patent/%s/en" % number


def find_markers(text, extra=()):
    low = text.lower()
    hits = []
    for k in list(SECRET_MARKERS) + list(extra):
        kk = k.lower().strip()
        if not kk:
            continue
        if kk == "nda":
            if re.search(r"\bnda\b", low):
                hits.append(k)
        elif kk in low:
            hits.append(k)
    return sorted(set(hits))


def office_text(path):
    """DOCX·PPTX 본문 글자만 대충 뽑기 (XML 태그 제거)."""
    parts = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if (n.startswith("word/") or n.startswith("ppt/slides/") or n == "docProps/core.xml") and n.endswith(".xml"):
                parts.append(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "ignore")))
    return " ".join(parts)


def word_count(text):
    return len(text.split())


def detect_kind(value):
    v = value.strip()
    if v.lower().startswith("text:"):
        return "text"
    if re.match(r"^[a-z][a-z0-9+.\-]*://", v, re.I):
        host = (urlparse(v).hostname or "").lower()
        return "youtube" if host in YOUTUBE_HOSTS else "web"
    if normalize_patent(v):
        return "patent"
    return "file"


def check_url(url, item):
    p = urlparse(url)
    host = (p.hostname or "").lower()
    if p.scheme not in ("http", "https") or not host:
        item["fail"].append("주소 형식이 아닙니다.")
        return
    if p.scheme == "http":
        item["warn"].append("HTTPS가 아닙니다. 공식 규칙은 HTTPS 공개 페이지이므로 https:// 로 바꿔 시도합니다.")
        item["value"] = "https://" + url[len("http://"):]
    if host in BLOCKED_HOSTS:
        item["fail"].append("Google Drive·Docs 주소는 API로 추가할 수 없습니다(400). Gemini Notebook 화면의 Drive 추가를 쓰거나 내용을 텍스트로 붙이세요.")
    if host == "localhost" or "." not in host:
        item["fail"].append("사내망·내 PC 주소는 Google 서버가 열 수 없습니다.")
    else:
        try:
            if ipaddress.ip_address(host).is_private:
                item["fail"].append("사설 IP 주소는 Google 서버가 열 수 없습니다.")
        except ValueError:
            pass


def check_youtube(url, item):
    check_url(url, item)
    p = urlparse(item["value"])
    host = (p.hostname or "").lower()
    ok = (host == "youtu.be" and len(p.path) > 1) or ("watch" in p.path and "v" in parse_qs(p.query))
    if not ok:
        item["warn"].append("공식 문서가 안내하는 형식은 watch?v= 주소와 youtu.be 짧은 주소입니다(쇼츠·재생목록은 실패할 수 있음).")
    item["warn"].append("공개 또는 일부 공개이고 자막이 있어야 합니다. 등록 뒤 상태(ACTIVE)를 확인하세요.")


def check_file(path, item, extra):
    if not os.path.isfile(path):
        item["fail"].append("파일이 없습니다: %s" % path)
        return
    ext = os.path.splitext(path)[1].lower()
    if ext in CONVERT_HINT:
        item["fail"].append(CONVERT_HINT[ext])
        return
    if ext not in SUPPORTED_EXT:
        item["fail"].append("지원 목록에 없는 형식(%s)입니다." % (ext or "확장자 없음"))
        return
    item["mime_type"] = SUPPORTED_EXT[ext]
    size = os.path.getsize(path)
    item["bytes"] = size
    if size == 0:
        item["fail"].append("빈 파일입니다.")
    if size > MAX_FILE_BYTES:
        item["fail"].append("200MiB를 넘습니다(%d바이트). 나눠서 올리세요." % size)
    hits = find_markers(os.path.basename(path), extra)
    text = None
    if ext in (".txt", ".md", ".csv"):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    elif ext in (".docx", ".pptx"):
        try:
            text = office_text(path)
        except zipfile.BadZipFile:
            item["fail"].append("DOCX/PPTX 파일이 손상됐습니다.")
    if text is not None:
        hits += find_markers(text, extra)
        if word_count(text) > MAX_WORDS:
            item["fail"].append("50만 단어를 넘습니다. 나눠서 올리세요.")
    else:
        item["warn"].append("이 형식(%s)은 도구가 본문을 읽지 못합니다. 비밀 표지가 없는지 사람이 열어 확인하세요." % ext)
    if hits:
        item["fail"].append("비밀 표지 발견: %s — 개인 계정 노트북에 올리지 않습니다." % ", ".join(sorted(set(hits))))


def check_text(content, item, extra):
    raw = content.encode("utf-8")
    if not content.strip():
        item["fail"].append("빈 텍스트입니다.")
    if len(raw) > MAX_TEXT_BYTES:
        item["fail"].append("텍스트가 1MB를 넘습니다(%d바이트). 나누거나 파일로 올리세요." % len(raw))
    if word_count(content) > MAX_WORDS:
        item["fail"].append("50만 단어를 넘습니다.")
    hits = find_markers(content, extra)
    if hits:
        item["fail"].append("비밀 표지 발견: %s — 개인 계정 노트북에 올리지 않습니다." % ", ".join(hits))
    item["mime_type"] = "text/markdown" if content.lstrip().startswith("#") else "text/plain"


def read_entries(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        data = f.read()
    lines = data.splitlines()
    head = lines[0].lower() if lines else ""
    entries = []
    if path.lower().endswith(".csv") and "value" in [h.strip() for h in head.split(",")]:
        for row in csv.DictReader(lines):
            v = (row.get("value") or "").strip()
            if v:
                entries.append({"value": v, "kind": (row.get("kind") or "").strip().lower(),
                                "title": (row.get("title") or "").strip()})
    else:
        for ln in lines:
            s = ln.strip()
            if s and not s.startswith("#"):
                entries.append({"value": s, "kind": "", "title": ""})
    return entries


def gate(entries, base_dir=".", extra=()):
    items, seen = [], set()
    for i, e in enumerate(entries, 1):
        value = e["value"]
        kind = e.get("kind") or detect_kind(value)
        item = {"no": i, "kind": kind, "input": value, "value": value, "title": e.get("title") or "",
                "warn": [], "fail": []}
        if kind == "text":
            content = value[5:].strip() if value.lower().startswith("text:") else value
            path = os.path.join(base_dir, content)
            if os.path.isfile(path) and os.path.splitext(path)[1].lower() in (".txt", ".md"):
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                item["title"] = item["title"] or os.path.basename(path)
            item["value"] = content
            check_text(content, item, extra)
            item["title"] = item["title"] or (content.strip().splitlines() or ["텍스트"])[0][:40]
        elif kind == "patent":
            num = normalize_patent(value)
            if not num:
                item["fail"].append("공보번호 형식을 알 수 없습니다(예: US11234567B2, KR102345678B1).")
            else:
                item["kind"] = "web"
                item["patent"] = num
                item["value"] = patent_url(num)
                item["title"] = item["title"] or num
                item["warn"].append("공보 웹페이지는 자동 접근이 막히면 FAILED가 됩니다. 확실히 하려면 공보 PDF를 파일로 올리세요.")
        elif kind == "youtube":
            check_youtube(value, item)
        elif kind == "web":
            check_url(value, item)
        elif kind == "file":
            path = value if os.path.isabs(value) else os.path.join(base_dir, value)
            item["value"] = path
            item["title"] = item["title"] or os.path.basename(path)
            check_file(path, item, extra)
        else:
            item["fail"].append("알 수 없는 kind: %s" % kind)
        key = (item["kind"], item["value"].rstrip("/").lower() if item["kind"] in ("web", "youtube") else item["value"])
        if not item["fail"] and key in seen:
            item["fail"].append("앞 항목과 중복입니다.")
        seen.add(key)
        item["status"] = "fail" if item["fail"] else ("warn" if item["warn"] else "ok")
        item["action"] = "skip" if item["fail"] else "add"
        items.append(item)
    return items


def to_markdown(items):
    n_ok = sum(1 for x in items if x["status"] == "ok")
    n_w = sum(1 for x in items if x["status"] == "warn")
    n_f = sum(1 for x in items if x["status"] == "fail")
    out = ["# 소스 점검표 (source_gate)", "",
           "- 전체 %d · 정상 %d · 경고 %d · 실패 %d (실패는 올리지 않음)" % (len(items), n_ok, n_w, n_f)]
    adds = sum(1 for x in items if x["action"] == "add")
    if adds > 20:
        out.append("- 올릴 항목이 %d개입니다. 소스 추가는 1인당 분당 20회 한도라 gn_api.py가 3초 간격으로 나눠 보냅니다." % adds)
    out += ["", "| # | 판정 | 종류 | 제목 | 내용 | 메모 |", "|---|---|---|---|---|---|"]
    label = {"ok": "정상", "warn": "경고", "fail": "**실패**"}
    for x in items:
        shown = x["value"] if x["kind"] != "text" else "(텍스트 %d자)" % len(x["value"])
        if x["kind"] == "file":
            shown = os.path.basename(x["value"])
        memo = " / ".join(x["fail"] + x["warn"]).replace("|", "/")
        out.append("| %d | %s | %s | %s | %s | %s |" % (x["no"], label[x["status"]], x["kind"],
                                                     x["title"].replace("|", "/"), shown.replace("|", "%7C"), memo))
    out += ["", "다음 단계: 실패 항목을 고치거나 빼고, 경고는 읽어 본 뒤 `gn_api.py add` 또는 Claude 커넥터로 등록합니다."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gemini Notebook 소스 목록 사전 점검")
    ap.add_argument("source_list", help="소스 목록 파일(.txt 한 줄에 하나 또는 .csv)")
    ap.add_argument("--plan", help="계획 JSON 저장 경로")
    ap.add_argument("--report", help="점검표 Markdown 저장 경로")
    ap.add_argument("--keywords", help="추가 비밀 표지 목록 파일(한 줄에 하나)")
    a = ap.parse_args(argv)
    extra = []
    if a.keywords:
        with open(a.keywords, encoding="utf-8") as f:
            extra = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    base = os.path.dirname(os.path.abspath(a.source_list))
    items = gate(read_entries(a.source_list), base, extra)
    md = to_markdown(items)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(md)
    if a.plan:
        os.makedirs(os.path.dirname(os.path.abspath(a.plan)), exist_ok=True)
        with open(a.plan, "w", encoding="utf-8") as f:
            json.dump({"items": items}, f, ensure_ascii=False, indent=2)
    sys.stdout.write(md)
    if any(x["status"] == "fail" for x in items):
        return 2
    return 1 if any(x["status"] == "warn" for x in items) else 0


if __name__ == "__main__":
    sys.exit(main())
