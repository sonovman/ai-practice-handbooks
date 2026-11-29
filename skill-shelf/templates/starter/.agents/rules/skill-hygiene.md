---
trigger: model_decision
description: 스킬을 설치·복사·이동·삭제하거나, 스킬이 엉뚱하게 불리거나 안 불릴 때, 대화 주제가 크게 바뀔 때 적용한다.
---

# 스킬 위생·작업대 규칙

1. 설치·이동 전 `python tools/skill_shelf.py audit --project .` 로 같은 이름(충돌)·비슷한 설명(중복 후보)·폴더 이중 중첩을 본다.
2. 같은 이름이 전역과 프로젝트에 다르게 있으면 어느 쪽이 쓰일지 설명하고(Claude Code: 전역 우선), 정리 방법을 제안한다.
3. 옮기기·펴기·격리는 미리보기 결과를 보여 주고 승인 후 `--apply`. 원본은 `~/.skill-archive/`에 백업된다.
4. 스킬이 안 불리면: 폴더 구조 → description 첫머리 → 새 대화(또는 /skills reload) 순서로 확인한다.
5. 대화 주제가 바뀌면 인계 메모(notes/handoff.md)를 쓰고 `/clear`를 권한다.
