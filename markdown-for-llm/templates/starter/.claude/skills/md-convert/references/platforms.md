# 각 AI에서 .md 쓰기 (2026. 12. 확인)

메뉴 이름은 자주 바뀐다. 기능 이름(프로젝트·스킬·지식 파일)으로 찾는다.

## 공통 — 어떤 채팅창이든
1. 점검·보정을 마친 .md를 **파일로 첨부**하거나, 짧으면 내용을 붙여 넣는다.
2. 첫 줄에 출처를 적는다: `> 원본: 2026 예산 보고.pdf · 변환 MarkItDown · 숫자 대조 완료`
3. 요청은 구체적으로: "아래 Markdown 문서의 표 2를 근거로, 집행률이 80% 미만인 항목과 그 이유를 3줄로. 문서에 없는 내용은 '문서에 없음'이라고 써."

## Claude (claude.ai · 데스크톱 앱)
- 채팅에 .md 첨부. 같은 문서를 계속 쓰면 **프로젝트**의 지식에 .md를 올린다.
- PDF를 그대로 올리면 쪽마다 글자와 쪽 그림을 함께 처리해 토큰이 더 든다. 그림이 중요하지 않으면 .md가 유리.
- 스킬 올리기: 설정 > 기능(Capabilities)에서 코드 실행을 켜고 → **사용자 지정(Customize) > 스킬 > + > 스킬 만들기 > 스킬 업로드** → `md-convert.zip`(폴더가 ZIP 맨 위).

## Claude Code (터미널) — MCP 연동
```powershell
uv tool install markitdown-mcp          # 또는 설치 없이 uvx 사용
claude mcp add markitdown -- uvx markitdown-mcp            # 이 폴더에서만(local)
claude mcp add -s user markitdown -- uvx markitdown-mcp    # 내 모든 프로젝트
claude mcp add -s project markitdown -- uvx markitdown-mcp # .mcp.json으로 팀 공유
claude mcp list
```
- 그다음 대화: "마크잇다운으로 `C:\work\md-lab\원본\보고서.pdf` 를 읽고 표 합계만 알려 줘."
- 도구는 `convert_to_markdown(uri)` 하나. 로컬 파일은 `file:` 주소로 읽는다.
- project 범위(.mcp.json)는 처음 `claude` 실행 때 승인을 묻는다.
- 서버는 사용자 권한으로 **어떤 파일이든, 인터넷 주소든** 읽을 수 있다. 기밀 폴더가 있는 PC에서는 Docker로 작업 폴더만 연결하는 방식을 고려한다.
- Claude Desktop 앱에 붙일 때 공식 README는 Docker 이미지 사용을 권한다.

## ChatGPT
- 채팅에 .md 첨부 또는 붙여 넣기. 반복 업무는 **프로젝트**에 .md를 올린다.
- 스킬: Business·Enterprise·Edu 등 지원 요금제에서 **스킬 > 추가(또는 만들기) > 컴퓨터에서 업로드**. 업로드하면 검사 뒤 쓸 수 있다. 관리자가 업로드 권한을 꺼 두었을 수 있다.
- 데스크톱·웹/모바일의 개인 스킬은 자동 동기화되지 않는다는 안내가 있다.

## Gemini (gemini.google.com)
- 채팅에 .md 첨부. 반복 업무는 **스킬**(예전 Gem을 대체)로 만든다.
- 스킬 올리기: 웹의 스킬 페이지(설정 > 스킬) > 업로드 → SKILL.md가 든 폴더(또는 파일). 모바일 앱에서는 업로드가 안 된다.
- 파일을 고치려면 스킬 전체를 다시 올린다. 인터넷이 필요한 스크립트는 지원하지 않는다(md_check.py는 오프라인이라 괜찮다).

## Microsoft 365 Copilot
- Copilot Chat에 .md 또는 원본을 첨부. 회사 계정이라 사내 데이터 보호 정책 안에서 처리된다.
- 스킬: 에이전트 > 더 보기 > 추가 > **스킬 업로드** — SKILL.md 단독 또는 SKILL.md가 ZIP **맨 위**에 있는 묶음(`md-convert-flat.zip`). 회사 전체 배포는 관리자 센터에서.

## Google Antigravity · Codex · Gemini CLI
- 작업 폴더에 `AGENTS.md` 와 `.agents/skills/md-convert/` 를 두면 에이전트가 읽는다.
- 터미널 권한이 있으므로 `md_batch.py` → `md_check.py` 를 직접 실행하게 한다.

## ZIP 두 가지
| 파일 | 구조 | 어디에 |
| --- | --- | --- |
| `md-convert.zip` | `md-convert/SKILL.md` (폴더가 맨 위) | Claude 앱 |
| `md-convert-flat.zip` | `SKILL.md` (맨 위) | M365 Copilot, 그 밖에 맨 위 SKILL.md를 요구하는 곳 |
| `md-convert/` 폴더 | 압축 없음 | Gemini 웹(폴더 업로드), ChatGPT, 에이전트 작업 폴더 |
