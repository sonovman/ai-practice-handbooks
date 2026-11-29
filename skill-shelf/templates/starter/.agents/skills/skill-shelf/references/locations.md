# 스킬 서랍 위치표 (2026. 11. 29. 공식 문서 기준)

| 에이전트 | 이 프로젝트만 | 모든 프로젝트(전역) | 비고 |
|---|---|---|---|
| Claude Code | `.claude/skills/` (하위 폴더·상위 폴더도 읽음) | `~/.claude/skills/` | 이름이 겹치면 기업 > 개인(전역) > 프로젝트. claude.ai 스킬은 `~/.claude/skills/synced/`로 내려받음(읽기 전용) |
| Codex | `.agents/skills/` (현재 폴더~저장소 루트) | `~/.agents/skills/` | 같은 이름은 합치지 않고 둘 다 보임. 초기 목록은 창의 2%(모르면 8,000자)로 제한 — 넘치면 일부 생략 |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` | CLI는 `~/.gemini/skills/`·`~/.gemini/antigravity-cli/skills/`도, IDE는 옛 `~/.gemini/antigravity/skills/`도 읽음 |
| claude.ai(웹·앱) | — | 계정(Customize → Skills) | ZIP 업로드(폴더가 ZIP 최상위), 설명 200자 이하 |
| ChatGPT | — | Skills(Business·Enterprise·Edu 등) | Create → Upload from your computer, 업로드 후 검사 |
| Microsoft 365 Copilot | — | Copilot Chat·Cowork Skills, 선언형 에이전트 Skills | 관리자 정책에 따라 배포·차단 |

Windows에서 `~` 는 `C:\Users\<계정>` 입니다(숨김 폴더: 탐색기 보기 → 숨긴 항목).
