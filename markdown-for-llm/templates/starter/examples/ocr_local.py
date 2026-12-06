"""스캔 PDF를 내 PC의 비전 모델(OpenAI 호환 서버)로 OCR해 .md로 저장한다.

필요: uv pip install "markitdown[all]" markitdown-ocr openai   (표준 라이브러리 도구가 아님)
예:   python examples/ocr_local.py "원본\\scanned.pdf" "결과\\scanned.pdf.md" --model <비전 모델>
      (기본 주소 http://localhost:11434/v1 은 Ollama의 OpenAI 호환 주소)

- 주소가 localhost/127.0.0.1 이 아니면 문서가 밖으로 나가므로 --allow-remote 없이는 멈춘다.
- llm_client 를 넘기지 않으면 markitdown-ocr 는 오류 없이 OCR을 건너뛴다 — 그래서 여기서는 항상 넘기고,
  결과에 OCR 표시가 하나도 없으면 실패로 알린다.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlparse


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--model", required=True, help="비전 지원 모델 이름")
    ap.add_argument("--base-url", default="http://localhost:11434/v1")
    ap.add_argument("--api-key", default="local", help="로컬 서버는 아무 값이나")
    ap.add_argument("--allow-remote", action="store_true", help="회사가 승인한 외부 주소일 때만")
    a = ap.parse_args()

    host = urlparse(a.base_url).hostname or ""
    if host not in ("localhost", "127.0.0.1", "::1") and not a.allow_remote:
        print(f"[멈춤] {host} 는 내 PC 밖입니다. 사내 승인을 받은 경우에만 --allow-remote 를 붙이세요.")
        return 2
    out = Path(a.out)
    if out.resolve() == Path(a.pdf).resolve():
        print("[멈춤] 결과 파일이 원본과 같습니다.")
        return 2

    from markitdown import MarkItDown
    from openai import OpenAI

    client = OpenAI(base_url=a.base_url, api_key=a.api_key)
    md = MarkItDown(enable_plugins=True, llm_client=client, llm_model=a.model)
    text = md.convert_local(a.pdf).markdown
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    n = text.count("[Image OCR]")
    print(f"OCR 블록 {n}개, {len(text)}자 → {out}")
    if n == 0:
        print("[확인] OCR 결과가 없습니다. 플러그인 설치(markitdown --list-plugins), 모델의 비전 지원, 서버 주소를 확인하세요.")
        return 1
    print("[확인] 모델이 읽은 글자는 틀릴 수 있습니다. 숫자·고유명사는 원본과 대조하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
