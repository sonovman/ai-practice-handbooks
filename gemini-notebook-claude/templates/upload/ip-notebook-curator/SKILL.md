---
name: ip-notebook-curator
description: 지식재산팀 업무용 Gemini Notebook(구 NotebookLM) 노트북을 설계하고 공개 소스를 점검·등록·보고할 때 사용한다. 선행조사, 경쟁사 공보 모니터링, 심사기준·판례 학습, OA 대응 공부.
---

# 지식재산팀 노트북 큐레이터

Claude가 웹을 찾아 소스를 고르고, 공식 Gemini Notebook 커넥터(MCP) 또는 `tools/gn_api.py`(REST)로 노트북에 채운 뒤, 결과를 표로 보고하는 절차입니다. 노트북에 묻고 오디오·보고서를 만드는 일은 Gemini Notebook 화면(또는 Gemini 앱)에서 사람이 합니다.

## 0. 확인 (매번)
- 사용할 계정이 **개인 Google 계정**인지 묻는다(공식 API는 공개 미리보기 동안 Workspace 계정 불가).
- 다룰 자료가 **공개 자료뿐**인지 확인한다. 아니면 멈추고 회사 계정·회사 승인 도구를 쓰라고 안내한다.

## 1. 노트북 설계
- 노트북 하나 = 질문 하나. 이름은 `업무-대상-날짜` (예: `선행조사-전고체전지-2026-12`).
- 사용 사례별 소스 구성은 `references/use-cases.md`.

## 2. 소스 찾기
- 사용자가 준 공보번호·주소를 먼저 넣고, 부족하면 웹 검색으로 공개 소스를 고른다.
- 고를 때 기준: 1차 자료(특허청·법원·표준 기구·저자 원문) 우선, 로그인·유료벽 없는 HTTPS, 유튜브는 자막 있는 공개 영상.
- 고른 목록을 `inbox/sources.txt` 로 저장한다(한 줄에 하나, 공보번호는 `US6285999B1` 형식).

## 3. 점검 (생략 금지)
```
python tools/source_gate.py inbox/sources.txt --plan work/plan.json --report work/gate-report.md
```
- [실패] 항목은 빼거나 고친다(Drive·Docs 주소 → 화면에서 Drive로 추가 또는 텍스트로, HWPX·XLSX → PDF·CSV로).
- [경고]의 "사람 확인 필요" 파일은 사용자 확인을 받는다.

## 4. 등록 — 둘 중 하나
- **커넥터(MCP)가 켜진 Claude**: `create_notebook` → 계획의 web·youtube·text 항목마다 `create_source` → `get_source`로 상태 확인. 파일은 MCP로 못 올리므로 5번 방법이나 화면 업로드로.
- **터미널(REST, 파일 포함)**:
```
python tools/gn_api.py create "선행조사-전고체전지-2026-12"
python tools/gn_api.py add work/plan.json --notebook notebooks/XXXX --out work/result.json --dry-run
python tools/gn_api.py add work/plan.json --notebook notebooks/XXXX --out work/result.json
```
- 소스 추가는 1인당 분당 20회 한도. 많으면 나눠서.

## 5. 보고
- `python tools/gn_api.py report work/result.json --md work/result.md` 또는 커넥터 결과로 같은 표를 만든다.
- 표: 번호 · 결과(성공/실패) · 종류 · 제목 · 사유(`references/error-codes.md`).
- 끝에 "노트북에서 물어볼 질문 5개"를 사용 사례에 맞게 제안한다(`references/use-cases.md`).

## 하지 않는 일
- 비밀 표지를 지워 점검을 통과시키기, 비공식 쿠키 도구·중계 서버 쓰기, 노트북 공유, 삭제(화면에서 사람이).
- 노트북 답변을 원문 확인 없이 의견서·보고서에 옮기기.
