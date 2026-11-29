---
trigger: model_decision
description: Orca에서 워크트리를 만들거나 다른 워크트리·에이전트에 작업을 나눠 줄 때, 결과를 main으로 합칠 때 적용한다.
---

# Orca 워크트리·오케스트레이션 안전 규칙

1. 워크트리를 만들기 전에 `python tools/orca_preflight.py`로 최초 커밋·orca.yaml·.worktreeinclude를 점검한다.
2. 워크트리 이름은 작업 단위로 짓는다(예: `claims`, `prior-art`, `chart`, `review`). 한 워크트리에 한 에이전트.
3. 같은 파일을 두 워커가 고치는 분배를 하지 않는다. 겹치면 순서를 의존 관계로 묶는다.
4. 결과 합치기는 코디네이터가 diff를 사람에게 보여 주고 승인받은 뒤에만 한다. 합친 뒤 쓰지 않는 워크트리는 정리를 제안한다.
5. 에이전트 권한은 Auto를 기본으로 한다. Yolo는 실험용 저장소(_sandbox)에서만 — 워크트리는 파일만 나눌 뿐 컴퓨터 전체를 격리하지 않는다.
