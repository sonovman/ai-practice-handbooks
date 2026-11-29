---
name: skill-shelf
description: 스킬이 많아져 중복·충돌·엉뚱한 호출이 생길 때 전역·프로젝트 스킬 서랍을 점검하고, 프로젝트로 격리하거나 다른 에이전트로 옮길 때 사용.
---

# 스킬 서랍 정리 (skill-shelf)

비유: 컨텍스트 윈도우는 사용자와 함께 쓰는 **작업대**, 스킬은 **서랍 속 도구**다. 모든 서랍의 이름표(이름+설명)는 대화마다 작업대에 올라오고, 도구 본문은 꺼낼 때만 올라온다. 서랍이 많고 이름표가 비슷하면 작업대가 좁아지고 엉뚱한 도구를 집는다.

## 1. 점검 (아무것도 바꾸지 않음)
```
python tools/skill_shelf.py audit --project . --report work/skill-audit.md
```
결과를 쉬운 말로 요약한다: ① 같은 이름·다른 내용(충돌) ② 같은 내용 여러 벌 ③ 비슷한 설명(중복 후보) ④ 구조 오류(이중 폴더·SKILL.md 없음·설명 없음) ⑤ 에이전트별 항상 올라가는 목록 크기(추정).

## 2. 정리 제안 → 승인 → 실행
| 문제 | 제안 | 명령(먼저 미리보기, 승인 후 --apply) |
|---|---|---|
| 한 겹 더 들어간 폴더 | 펴기 | `skill_shelf.py fix-nesting <폴더>` |
| 이 프로젝트에서만 쓰는 전역 스킬 | 프로젝트로 격리 | `skill_shelf.py isolate <이름> --project .` |
| 다른 에이전트에서도 쓰고 싶음 | 서랍 이사 | `skill_shelf.py migrate <폴더> --to agents|claude|gemini|project` |
| 같은 이름·다른 내용 | 하나로 합치기 | 두 폴더 diff를 보여 주고 사용자가 고른 쪽만 남김 |
| 비슷한 설명 | 합치거나 설명 첫머리를 구분 | 수정안 제시 후 승인 |

- 기본은 **프로젝트 격리**. 정말 모든 프로젝트에서 쓰는 몇 개만 전역에 둔다.
- Codex 공식 사용자 위치는 `~/.agents/skills`, Claude Code는 `~/.claude/skills`, Antigravity는 `~/.gemini/config/skills`. 자세한 표는 [references/locations.md](references/locations.md).
- 실행 후 다시 audit 해서 '실패'가 0인지 보여 준다.

## 3. 작업대 관리 조언
- 주제가 바뀌면: 인계 메모(`notes/handoff.md`) → `/clear`(Codex `/clear`·`/new`).
- 같은 일이 길어지면: `/compact`(무엇을 남길지 한 줄 지시를 붙인다).
- 작업대 사용량: Claude Code `/context`·`/skill-doctor`, Codex `/status`.

## 하지 않는 것
- 승인 없이 스킬 삭제·덮어쓰기, `synced/`(claude.ai 동기화) 폴더 직접 수정, 출처를 모르는 스킬 무검토 설치.
