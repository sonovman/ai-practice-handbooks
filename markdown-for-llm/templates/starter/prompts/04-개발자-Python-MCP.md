# 04 개발자용 — Python·MCP 파이프라인 요청

```text
MarkItDown으로 문서 전처리 파이프라인을 만들어 줘. Windows, uv 가상환경.

- 입력: in/ (하위 폴더 포함, pdf·docx·xlsx·pptx)
- 출력: out/<같은 하위 경로>/<원래이름>.<확장자>.md, 기록 out/_convert_log.csv
- API: MarkItDown(enable_plugins=False).convert_local(path) 만 사용(convert() 금지)
- 이미 있는 결과는 건너뛰고, 실패해도 다음 파일로 계속
- 변환 뒤 빈 결과·'## Page N'만 있는 결과는 scanned 목록으로 따로 모아 줘
- 스캔본 OCR은 markitdown-ocr + OpenAI 호환 로컬 서버(base_url=http://localhost:11434/v1)로, 주소가 localhost가 아니면 멈추게
- pytest 시험: 원본 폴더 안쪽 출력 금지, 이름 충돌, 빈 결과 판정
- 의존성은 pyproject.toml에 "markitdown[all]", markitdown-ocr, openai
```

## Claude Code에 MCP로 붙여 쓰기
```powershell
claude mcp add markitdown -- uvx markitdown-mcp
claude mcp list
```
```text
마크잇다운으로 C:\work\md-lab\in\보고서.pdf 를 읽고, 표가 있으면 원본 칸 구조대로 다시 정리해서
out\보고서.pdf.md 로 저장해 줘. 저장 뒤 python tools/md_check.py out 결과를 보여 줘.
```
- 키트의 `tools/mcp_smoke.py -- uvx markitdown-mcp` 로 서버가 뜨는지 먼저 확인하면 연결 문제를 빨리 가른다.
