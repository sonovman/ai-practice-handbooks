# Orca 오케스트라 실행 순서

> 명령 형식은 Orca 버전마다 다르다. **시작 전에 반드시** `orca skills get orchestration --full`로 지금 설치된 버전의 안내를 읽고,
> 이 파일·tasks·prompts의 명령을 `orca agent-context --json > work/orca-schema.json` → `python tools/orca_cmd_check.py work/orca-schema.json .agents prompts tasks`로 대조한다.
> 아래는 Orca CLI 1.4.282 폴더 프로젝트에서 대조한 형식이다. 다른 버전의 문서는 `task-create` → `worker-start --task <id>` → `check --wait` 흐름을 쓴다.

## 폴더 프로젝트 (권장)
사건 기록은 git에 넣지 않으므로 Orca에 **폴더**로 등록한다. 새 워크트리를 만들지 않고(`--worktree current`) 워커마다 쓰는 폴더(`work/T1`, `work/T2` …)를 나눈다.

1. 상태: `orca status` — runtimeReachable이 true인지.
2. 실행 묶음: `orca orchestration run-create --environment local --objective "MATTER 사내 대응 S1"`
3. 첫 워커 둘(S1, 서로 다른 모델):
   `orca orchestration worker-start --environment local --spec-file tasks/T1.md --task-title "T1 분해" --worktree current --agent claude`
   T1 결과를 읽고 쓸 만하면:
   `orca orchestration worker-start --environment local --spec-file tasks/T2.md --task-title "T2 대조" --worktree current --agent codex`
4. **시작했으면 차례를 끝낸다**(1.4.282 안내). 반복 확인하지 않는다. 워커가 끝나거나 물으면 Orca가 코디네이터를 깨운다.
   버전 안내가 `check --wait`를 쓰라고 하면 그대로 따른다(메시지를 모두 처리하고 `--ack`).
5. 질문이 오면: 과제 파일에서 답이 나오면 `orca orchestration reply --id <메시지ID> --body "답"`, 아니면 사람에게 먼저 묻는다.
6. 결과 읽기: `orca orchestration worker-read --dispatch <디스패치ID>`와 `work/` 파일. 목록: `orca orchestration worker-list --environment local`
7. 추가 지시: `orca orchestration send --to dispatch:<디스패치ID> --subject "보완" --body "내용"`
8. 사람 관문: `gates/G*.md`를 보여 주고 대화로 답을 받는다. Orca 화면에 남기려면
   `orca orchestration gate-create --task <작업ID> --question "G1: 구성요소·예비 쟁점을 확정할까요?"` → 답을 받은 뒤 `orca orchestration gate-resolve --id <관문ID> --resolution "진행"`
9. `worker-start`가 실패하면 다시 실행하지 말고 오류의 단계(failedStage)를 읽어 사람에게 알린다.

## 단계별 워커 순서
| 차례 | 동시에 | 에이전트 |
|---|---|---|
| S1 | T1 → (읽고) T2 | claude → codex |
| G1 후 | T3 → (읽고) T4 | claude → codex |
| G2 후(답변 기록 뒤) | T5 | codex |
| T5 후 | T6 → (읽고) T7 | claude → codex |
| G3 후(대리인 서면 받은 뒤) | T8a 검수 · T8b 대조 | claude · codex |
| 수시 | T9 | public-room 프로젝트의 codex 또는 antigravity |

## 모델·권한
- 모델을 따로 적지 않으면 각 CLI 기본 모델. 바꿀 때는 `--model`(필요하면 `--effort`)을 붙이되 **쓴 모델 ≠ 공격 모델**은 지킨다.
- 사건 폴더의 에이전트 권한은 Auto 또는 Manual. 전체 허용은 연습 폴더에서만.
