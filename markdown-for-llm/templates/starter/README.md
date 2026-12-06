# 문서 → Markdown 작업 키트 (핸드북 49)

문서를 AI에 넘기기 전에 Markdown(.md)으로 바꾸고, 기계로 점검하고, 사람이 숫자를 대조하는 작업 폴더입니다.

## 처음 한 번
```powershell
winget install --id=astral-sh.uv -e        # uv 설치(창을 다시 연다)
uv tool install "markitdown[all]"          # markitdown 명령
uv tool install markitdown-mcp             # Claude Code에 붙일 MCP 서버(선택)
markitdown --version
```

## 매번
```powershell
# 1) in\ 에 원본의 '복사본'을 넣는다
python tools\md_batch.py --in in --out out
python tools\md_check.py out --numbers out\numbers.csv
# 2) 멈춤(스캔 PDF)은 examples\ocr_local.py, 확인 항목은 직접 보정
# 3) out\numbers.csv 마지막 칸(O/X)을 원본과 대조해 채운다
```

## 들어 있는 것
| 경로 | 내용 |
| --- | --- |
| `AGENTS.md`, `CLAUDE.md` | 에이전트가 항상 따르는 규칙(원본 읽기만, 결과는 out, 로컬 변환) |
| `.agents/rules/doc-security.md` | 문서 반출 규칙(trigger: model_decision) |
| `.agents/skills/md-convert/` | 스킬 원본(SKILL.md + references + scripts) |
| `.claude/skills/md-convert/` | Claude Code용 사본(`tools/build_upload.py` 가 맞춘다) |
| `.mcp.json` | Claude Code 프로젝트 범위 MCP 예시(`uvx markitdown-mcp`) |
| `tools/md_batch.py` | 폴더 일괄 변환(원본 보호·이름 충돌 방지·기록 CSV) |
| `tools/md_check.py` | 변환 결과 점검(스캔 의심·제목·표·그림·깨진 글자·숫자 목록) |
| `tools/mcp_smoke.py` | MCP 서버가 뜨는지 직접 시험 |
| `tools/build_upload.py` | 스킬 점검 + 업로드 묶음(md-convert.zip · -flat.zip · 폴더) |
| `tools/test_*.py` | 시험 23개: `python -m unittest discover -s tools -p "test_*.py"` |
| `examples/ocr_local.py` | 스캔 PDF를 내 PC의 비전 모델로 OCR(markitdown-ocr·openai 필요) |
| `prompts/` | 초보자 설치·넘기기·스킬 만들기·개발자 파이프라인 프롬프트 |

`tools/` 는 Python 표준 라이브러리만 씁니다(변환 자체는 설치한 markitdown 명령을 부릅니다).
