# 스킬 서랍 점검 결과

- 찾은 스킬 9개 (이름 기준 6종)
- 프로젝트: `D:/work/patent-project`

## 에이전트별 '항상 올라가는 목록' (추정)

| 에이전트 | 보이는 스킬 | 이름+설명 글자 수 | 토큰 추정 |
|---|---|---|---|
| Claude Code | 5 | 179 | 약 83 |
| Codex | 4 | 162 | 약 78 |
| Antigravity | 1 | 39 | 약 19 |

- 프로젝트 지침(CLAUDE.md·AGENTS.md) 토큰 추정: 약 337 — 대화를 시작할 때마다 작업대에 먼저 올라갑니다.

## 발견 사항

| 수준 | 대상 | 내용 | 조치 |
|---|---|---|---|
| 참고 | blog-polish | 'blog-polish' — 같은 내용 2벌(Claude Code 전역 / 공용 전역 ~/.agents (Codex 공식)) | 에이전트마다 필요해서 둔 사본이면 정상. 원본 하나를 정하고 고칠 때 함께 맞추세요. |
| 참고 | claim-chart | 'claim-chart' — 같은 내용 2벌(프로젝트 .agents (Codex·Antigravity) / 프로젝트 .claude (Claude Code)) | 에이전트마다 필요해서 둔 사본이면 정상. 원본 하나를 정하고 고칠 때 함께 맞추세요. |
| 참고 | report-writer | 'report-writer' — 같은 내용 2벌(Claude Code 전역 / 공용 전역 ~/.agents (Codex 공식)) | 에이전트마다 필요해서 둔 사본이면 정상. 원본 하나를 정하고 고칠 때 함께 맞추세요. |

## 스킬 목록

| 이름 | 서랍 | 설명(앞부분) |
|---|---|---|
| blog-polish | Claude Code 전역 | 블로그 글을 자연스럽게 윤문할 때 사용 |
| blog-polish | 공용 전역 ~/.agents (Codex 공식) | 블로그 글을 자연스럽게 윤문할 때 사용 |
| brand-voice | claude.ai 동기화(읽기 전용) | 회사 브랜드 문체로 글을 다듬을 때 사용 |
| claim-chart | 프로젝트 .agents (Codex·Antigravity) | 청구항 구성요소와 선행문헌을 대응표로 만들 때 사용 |
| claim-chart | 프로젝트 .claude (Claude Code) | 청구항 구성요소와 선행문헌을 대응표로 만들 때 사용 |
| kipris-search | Claude Code 전역 | KIPRIS에서 특허를 검색할 때 사용 |
| memo-writer | Codex 옛 위치 ~/.codex | 회의록·통화 메모를 한 쪽 요약으로 정리할 때 사용(보고서 양식 아님) |
| report-writer | Claude Code 전역 | 회사 보고서 초안을 정해진 양식으로 작성할 때 사용 |
| report-writer | 공용 전역 ~/.agents (Codex 공식) | 회사 보고서 초안을 정해진 양식으로 작성할 때 사용 |

※ 토큰 수는 글자 수로 어림한 값입니다. 정확한 값은 Claude Code의 /context·/skill-doctor, Codex의 /status로 확인하세요.

