# AGENTS.md — 문서 → Markdown 작업 폴더 규칙 (항상 적용)

이 폴더는 문서를 AI 입력용 Markdown(.md)으로 바꾸는 작업 공간이다. 국문으로 답한다.

## 폴더
- `in/` — 원본의 **복사본**. 읽기만 한다. 고치거나 지우거나 옮기지 않는다.
- `out/` — 변환 결과(.md)와 `_convert_log.csv`, `numbers.csv`.
- `tools/` — `md_batch.py`(일괄 변환), `md_check.py`(점검), `mcp_smoke.py`(MCP 시험). 표준 라이브러리만.
- `examples/ocr_local.py` — 스캔 PDF 로컬 OCR(markitdown-ocr·openai 필요).
- `.agents/skills/md-convert/` — 절차 스킬. 변환을 부탁받으면 이 스킬을 따른다.

## 규칙
1. 결과는 항상 `out/`(원본 밖)에 쓴다. 원본과 같은 폴더에 쓰지 않는다.
2. 문서를 웹 변환 사이트나 개인이 운영하는 공개 서버로 보내지 않는다. 변환은 이 PC에서 한다.
3. 외부 비전 모델·클라우드 OCR은 사용자가 명시적으로 승인했을 때만 쓴다.
4. 변환 뒤에는 반드시 `python tools/md_check.py out --numbers out/numbers.csv` 를 돌리고 결과를 보고한다.
5. 금액·날짜·합계는 사용자가 원본과 대조하기 전에는 "확인 필요"로 표시한다.
6. 파일 이름에 띄어쓰기가 있으면 경로를 큰따옴표로 감싼다.
7. 패키지 설치·업데이트는 사용자에게 먼저 묻는다.
