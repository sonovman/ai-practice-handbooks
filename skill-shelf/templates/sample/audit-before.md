# 스킬 서랍 점검 결과

- 찾은 스킬 8개 (이름 기준 5종)
- 프로젝트: `D:/work/patent-project`

## 에이전트별 '항상 올라가는 목록' (추정)

| 에이전트 | 보이는 스킬 | 이름+설명 글자 수 | 토큰 추정 |
|---|---|---|---|
| Claude Code | 4 | 145 | 약 69 |
| Codex | 3 | 119 | 약 58 |
| Antigravity | 0 | 0 | 약 0 |

- 프로젝트 지침(CLAUDE.md·AGENTS.md) 토큰 추정: 약 337 — 대화를 시작할 때마다 작업대에 먼저 올라갑니다.

## 발견 사항

| 수준 | 대상 | 내용 | 조치 |
|---|---|---|---|
| 실패 | C:/Users/me/.claude/skills/kipris-search | 폴더가 한 겹 더 들어가 있어 인식되지 않습니다: kipris-search/kipris-search/SKILL.md | python tools/skill_shelf.py fix-nesting "C:/Users/me/.claude/skills/kipris-search" --apply |
| 실패 | claim-chart | 'claim-chart' — 같은 이름, 다른 내용 3벌: Claude Code 전역 / 공용 전역 ~/.agents (Codex 공식) / 프로젝트 .claude (Claude Code) — Claude Code는 전역(개인)이 프로젝트보다 우선하므로 프로젝트 쪽이 가려집니다 | 전역 쪽을 프로젝트로 격리: python tools/skill_shelf.py isolate claim-chart --project . --apply |
| 경고 | memo-writer ~ report-writer | 설명이 비슷합니다(유사도 0.71) — 에이전트가 엉뚱한 쪽을 고를 수 있음 | 하나로 합치거나, 설명 첫머리에 서로 다른 용도(대상·상황)를 분명히 쓰세요. |
| 참고 | report-writer | 'report-writer' — 같은 내용 2벌(Claude Code 전역 / 공용 전역 ~/.agents (Codex 공식)) | 에이전트마다 필요해서 둔 사본이면 정상. 원본 하나를 정하고 고칠 때 함께 맞추세요. |

## 스킬 목록

| 이름 | 서랍 | 설명(앞부분) |
|---|---|---|
| blog-polish | Claude Code 전역 | 블로그 글을 자연스럽게 윤문할 때 사용 |
| brand-voice | claude.ai 동기화(읽기 전용) | 회사 브랜드 문체로 글을 다듬을 때 사용 |
| claim-chart | Claude Code 전역 | 청구항 구성요소와 선행문헌을 대응표로 만들 때 사용 |
| claim-chart | 공용 전역 ~/.agents (Codex 공식) | 청구항 구성요소와 선행문헌을 대응표로 만들 때 사용 |
| claim-chart | 프로젝트 .claude (Claude Code) | 이 사건용 클레임 차트 양식으로 만들 때 사용 |
| memo-writer | Codex 옛 위치 ~/.codex | 회사 보고서 초안을 정해진 양식으로 정리할 때 사용 |
| report-writer | Claude Code 전역 | 회사 보고서 초안을 정해진 양식으로 작성할 때 사용 |
| report-writer | 공용 전역 ~/.agents (Codex 공식) | 회사 보고서 초안을 정해진 양식으로 작성할 때 사용 |

※ 토큰 수는 글자 수로 어림한 값입니다. 정확한 값은 Claude Code의 /context·/skill-doctor, Codex의 /status로 확인하세요.

