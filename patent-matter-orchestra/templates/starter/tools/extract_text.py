# -*- coding: utf-8 -*-
"""PDF → 대조용 텍스트(record/text/<이름>.txt, 쪽마다 '=== N면 ===').
글자 추출에는 pypdf가 필요합니다(표준 라이브러리 밖, 이 도구만 예외):
    python -m pip install pypdf      또는   uv run --with pypdf python tools/extract_text.py
스캔 PDF(글자 없는 그림)는 빈 쪽으로 나옵니다 — 그 쪽은 원본을 눈으로 봅니다.
사용: python tools/extract_text.py [record 아래 PDF 경로 …]   (생략하면 record/ 전체)"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, write_text, ROOT
from record_index import EX


def format_pages(texts):
    """쪽별 문자열 목록 → 표시가 붙은 하나의 텍스트, 빈 쪽 번호 목록."""
    out, empty = [], []
    for i, t in enumerate(texts, 1):
        t = (t or "").strip()
        if not t:
            empty.append(i)
        out.append(f"=== {i}면 ===\n{t}")
    return "\n".join(out) + "\n", empty


def target_name(pdf):
    m = EX.search(pdf.stem)
    return (m.group(1) + str(int(m.group(2))) + (f"-{int(m.group(3))}" if m.group(3) else "")) if m else pdf.stem


def main():
    utf8()
    try:
        from pypdf import PdfReader
    except ImportError:
        print("pypdf가 없습니다: python -m pip install pypdf  (또는 uv run --with pypdf …)")
        return 1
    files = [Path(x) for x in sys.argv[1:]] or sorted(p for p in (ROOT / "record").rglob("*.pdf") if "internal" not in p.parts)
    for pdf in files:
        text, empty = format_pages([pg.extract_text() for pg in PdfReader(str(pdf)).pages])
        dst = ROOT / "record/text" / f"{target_name(pdf)}.txt"
        write_text(dst, text)
        print(f"{pdf.name} → {dst.name}" + (f" · 글자 없는 쪽 {empty} (스캔 — 원본 확인)" if empty else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
