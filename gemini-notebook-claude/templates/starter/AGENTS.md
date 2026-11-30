# AGENTS.md — 지식재산팀 노트북 작업 폴더의 늘 지킬 약속

Claude Code · Codex · Antigravity · Gemini CLI가 이 폴더에서 먼저 읽는 규칙입니다. 짧게 유지합니다.

## 기본
- 답과 보고는 한국어로. 모르면 추측하지 말고 묻는다.
- 큰 작업은 먼저 3줄 계획과 등록할 소스 목록을 보여 주고 승인을 받는다.

## 무엇을 올리나 (가장 중요)
- 개인 Google 계정의 Gemini Notebook에는 **공개 자료만** 올린다: 공개·등록 공보, 심사기준·법령·판례, 공개 논문·표준, 공개 웹 기사, 자막 있는 공개 영상.
- 미공개 발명, 발명신고서, 출원 전 명세서, 의견서·감정서 초안, 소송·라이선스 전략, 계약서, NDA 자료는 올리지 않는다. 회사 계정과 회사가 승인한 도구에서만 다룬다.
- 등록 전에 반드시 `python tools/source_gate.py <목록> --plan work/plan.json --report work/gate-report.md` 를 돌려 [실패] 0건을 확인한다.

## 연결 방식
- Google 공식 주소만 쓴다: MCP `https://notebook.googleapis.com/mcp`, REST `https://notebook.googleapis.com`.
- 개인이 운영하는 중계 서버·확장 프로그램이 주는 MCP 주소, 브라우저 쿠키를 빼내는 비공식 도구는 쓰지 않는다.
- 토큰·Client Secret은 파일·코드·대화에 적지 않는다. 환경 변수나 각 앱의 설정 화면에만 넣는다.

## 등록 뒤
- 소스마다 상태가 ACTIVE인지 확인하고, 실패(FAILED)는 사유와 함께 표로 보고한다.
- API로는 삭제가 안 된다. 지울 것은 사람이 Gemini Notebook 화면에서 지운다.
- 노트북 답변을 인용할 때는 근거 소스의 해당 부분을 열어 확인한다. 청구항 번호·인용 단락·날짜는 원문과 대조한다.

## 세부 절차
- 노트북 설계·소스 수집·결과 보고: `.agents/skills/ip-notebook-curator/SKILL.md`
