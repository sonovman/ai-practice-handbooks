# Orca 오케스트레이션 명령 흐름 (특허분석용 예)

> 공식 문서(orca.dev/docs/cli/orchestration)의 명령 형식을 따랐습니다. 버전에 따라 옵션이 바뀔 수 있으니
> 실행 전 `orca skills get orchestration --full`로 최신 안내를 확인하세요. `<...>`는 앞 명령의 JSON 결과에서 받은 값입니다.

```
orca status --json                                           # 런타임 응답 확인
orca orchestration run-create --objective "청구항 1 침해 가능성 예비 분석" --json

orca orchestration task-create --task-title "T1 청구항 분해" --spec "inbox/claims.txt 청구항 1을 구성요소 표로. AGENTS.md 규칙" --json
orca orchestration task-create --task-title "T2 선행조사" --spec "기준일 이전 문헌 후보 10건, 번호·공개일·문단" --json
orca orchestration task-create --task-title "T3 클레임 차트" --spec "T1×T2 대응표" --json
orca orchestration task-create --task-title "T4 교차검토" --spec "T3 반대 논리·누락" --json

orca orchestration worker-start --task <T1> --worktree new-child --name claims    --agent codex       --json
orca orchestration worker-start --task <T2> --worktree new-child --name prior-art --agent antigravity --json

orca orchestration check --wait --types worker_done,escalation,question --timeout-ms 900000 --json
orca orchestration check --ack <deliveryId> --wait --types worker_done,escalation,question --timeout-ms 900000 --json

orca orchestration worker-start --task <T3> --worktree new-child --name chart  --agent claude --json
orca orchestration worker-start --task <T4> --worktree new-child --name review --agent codex  --json

orca orchestration gate-create --task <T4> --question "보고서로 정리할까요?" --options '["진행","보완","중단"]' --json
# 사람이 Orca에서 답하거나: orca orchestration gate-resolve --id <gateId> --resolution "진행" --json
orca orchestration task-list --json
```

워커 쪽(각 워크트리의 에이전트):
```
orca orchestration ask --to <coordinatorHandle> --question "기준일을 우선일로 볼까요, 출원일로 볼까요?" --options "우선일,출원일" --timeout-ms 600000 --json
orca orchestration send --type worker_done --subject "T1 완료" --body "결론 3줄 / work/claims/elements.md / 미확인: 용어 '모듈' 정의" --task-id <T1> --dispatch-id <dispatchId> --outcome succeeded --json
```
- `worker_done`은 작업마다 정확히 한 번, task와 dispatch ID를 함께.
- 그룹 주소(`@codex`, `@claude` 등)는 공지용이며 `worker_done`에는 쓰지 않습니다.
