# 시나리오 B — 심판 전문 모듈 의뢰 → 공격 검토 → 주장 선택 → 구술심리 준비

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## B-1 상위 계층: 'I-002 구성 대비가 부족' → 심판 모듈 작업지시서 점검

```
$ python tools/contract_check.py <사건 작업장> tasks/DEMO-TASK-TR-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-002 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 실패 | 선행 승인 | APR-BASIS-APPROVAL-001 없음 — 사람 결정 전에는 시작하지 않음 |
| 실패 | 승인 종류 | tribunal-rebuttal 모듈에 필요한 승인 없음: BASIS_APPROVAL |
| 통과 | 쓰기 범위 | work/DEMO-TASK-TR-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 2 · 주의 0 · 미검증 0 · 통과 5 → 전체 실패
중복 실행 방지 키: 4380d2f5c85f6eeb
(종료코드 1)
```
→ 기준 승인 전에는 시작하지 않습니다.
(사람이 BASIS_APPROVAL을 기록함 — APR-BASIS-APPROVAL-001)
```
$ python tools/contract_check.py <사건 작업장> tasks/DEMO-TASK-TR-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-002 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 선행 승인 | APR-BASIS-APPROVAL-001 (BASIS_APPROVAL) 유효 |
| 통과 | 쓰기 범위 | work/DEMO-TASK-TR-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 6 → 전체 통과
중복 실행 방지 키: 4380d2f5c85f6eeb
(종료코드 0)
```

## B-2 수동 실행(두 CLI) — 시작 기록과 인계 카드, 중복 시작 차단

```
$ python tools/run_adapter.py dispatch <사건 작업장> tasks/DEMO-TASK-TR-001.json --mode two-cli --roles <사건 작업장>/config/roles.json
시작: 시작 기록 + 인계 카드 tasks/cards/DEMO-TASK-TR-001-attempt-001.md
중복 방지 키: 4380d2f5c85f6eeb
(종료코드 0)
```
```
$ python tools/run_adapter.py dispatch <사건 작업장> tasks/DEMO-TASK-TR-001.json --mode two-cli --roles <사건 작업장>/config/roles.json
보류: 같은 키의 실행이 진행 중(DEMO-TASK-TR-001 attempt-001) — 새 워커를 시작하지 않음
중복 방지 키: 4380d2f5c85f6eeb
(종료코드 1)
```

## B-3 워커 회신 1차 — 해시를 미리 채우고 원본 위치 없이 '확인된 사실'

```
$ python tools/run_adapter.py event <사건 작업장> --event-id EV-0001 --type done --task DEMO-TASK-TR-001 --attempt attempt-001
반영: done DEMO-TASK-TR-001 attempt-001 — 실행 완료 ≠ 검증 완료 → result_check.py로 결과물 점검
(종료코드 0)
```
```
$ python tools/run_adapter.py event <사건 작업장> --event-id EV-0001 --type done --task DEMO-TASK-TR-001 --attempt attempt-001
이미 반영한 이벤트(EV-0001) — 무시
(종료코드 1)
```
→ 같은 완료 이벤트는 한 번만 반영.
```
$ python tools/result_check.py <사건 작업장> tasks/DEMO-TASK-TR-001.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 실패 | 산출물 해시 | 다시 계산한 값과 다름: work/DEMO-TASK-TR-001/attempt-001/argument.md |
| 실패 | 산출물 해시 | 다시 계산한 값과 다름: work/DEMO-TASK-TR-001/attempt-001/evidence-links.csv |
| 실패 | 산출물 해시 | 다시 계산한 값과 다름: work/DEMO-TASK-TR-001/attempt-001/risks.md |
| 실패 | 근거 위치 | 확인된 사실인데 원본 위치 없음: A-001 |
| 실패 | 다음 처리 | 채택하지 않음 — 수정·재시도(새 attempt) 또는 보완 요청 |

합계: 실패 5 · 주의 0 · 미검증 0 · 통과 2 → 전체 실패
(종료코드 1)
```
→ 실행은 끝났지만 결과물 점검 실패 — 채택하지 않고 새 attempt로 재시도.

## B-4 재시도(attempt-002, retry_of=attempt-001) — 이전 결과는 미채택으로 보존

```
$ python tools/run_adapter.py dispatch <사건 작업장> tasks/DEMO-TASK-TR-001.json --mode two-cli --roles <사건 작업장>/config/roles.json
시작: 시작 기록 + 인계 카드 tasks/cards/DEMO-TASK-TR-001-attempt-002.md
중복 방지 키: 4380d2f5c85f6eeb
(종료코드 0)
```
```
$ python tools/result_check.py <사건 작업장> tasks/DEMO-TASK-TR-001.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | argument.md |
| 통과 | 산출물 해시 | evidence-links.csv |
| 통과 | 산출물 해시 | risks.md |
| 미검증 | 자체 검사 | 미검증(통과로 보지 않음): 원본 시각 확인 |
| 통과 | 근거 연결 | 진술 성격·원본 위치 형식 통과 |
| 통과 | 다음 처리 | 상위 검수 대기 — 자동 채택하지 않음 |

합계: 실패 0 · 주의 0 · 미검증 1 · 통과 7 → 전체 미검증
(종료코드 0)
```

## B-5 반대편 검토 — 역할·모델 계열 독립성

```
$ python tools/contract_check.py <사건 작업장> tasks/DEMO-TASK-TR-002.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-002 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 선행 승인 | APR-BASIS-APPROVAL-001 (BASIS_APPROVAL) 유효 |
| 통과 | 쓰기 범위 | work/DEMO-TASK-TR-002/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |
| 주의 | 독립성 | 작성 작업(DEMO-TASK-TR-001)과 같은 모델 계열 — review_mode=same_model_new_session으로 기록 |

합계: 실패 0 · 주의 1 · 미검증 0 · 통과 6 → 전체 주의
중복 실행 방지 키: cce0f472ca56741d
(종료코드 0)
```
→ 같은 계열의 새 세션은 '주의' — 검증 수준을 낮춰 기록합니다.
```
$ python tools/contract_check.py <사건 작업장> tasks/DEMO-TASK-TR-002.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-002 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 선행 승인 | APR-BASIS-APPROVAL-001 (BASIS_APPROVAL) 유효 |
| 통과 | 쓰기 범위 | work/DEMO-TASK-TR-002/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |
| 통과 | 독립성 | 작성 작업(DEMO-TASK-TR-001)과 다른 계열 — cross_model |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 7 → 전체 통과
중복 실행 방지 키: cce0f472ca56741d
(종료코드 0)
```
```
$ python tools/result_check.py <사건 작업장> tasks/DEMO-TASK-TR-002.json --review work/DEMO-TASK-TR-002/attempt-001/attack.md --summary reviews/coordinator-summary-v0.md
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | attack.md |
| 실패 | 반대 의견 보존 | 요약에서 빠진 반대 의견·미확인 사항: OBJ-002 |
| 실패 | 다음 처리 | 채택하지 않음 — 수정·재시도(새 attempt) 또는 보완 요청 |

합계: 실패 2 · 주의 0 · 미검증 0 · 통과 3 → 전체 실패
(종료코드 1)
```
→ 요약하면서 OBJ-002(가장 아픈 반대 논리)가 빠짐 — 실패.
```
$ python tools/result_check.py <사건 작업장> tasks/DEMO-TASK-TR-002.json --review work/DEMO-TASK-TR-002/attempt-001/attack.md --summary reviews/coordinator-summary-v1.md
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | attack.md |
| 통과 | 반대 의견 보존 | 검토의 4개 항목이 모두 남아 있음 |
| 통과 | 다음 처리 | 상위 검수 대기 — 자동 채택하지 않음 |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 5 → 전체 통과
(종료코드 0)
```

## B-6 주장 선택 — 사람 승인과 Orca 관문 대조

```
$ python tools/approval_check.py record <사건 작업장> --type POSITION_APPROVAL --decision approved_with_conditions --actor HUMAN-01 --artifact work/DEMO-TASK-TR-001/attempt-002/argument.md --artifact reviews/coordinator-summary-v1.md --snapshot DEMO-SNAPSHOT-001 --condition "A-001 주위적 · A-003 예비적 · OBJ-002 해소 전 A-001 표현 완화" --unresolved OBJ-002 --unresolved U-001
승인 기록: approvals/APR-POSITION-APPROVAL-001.json (POSITION_APPROVAL · approved_with_conditions)
(종료코드 0)
```
```
$ python tools/approval_check.py status <사건 작업장> --orca-gates audit/orca-gates.json
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | APR-BASIS-APPROVAL-001 | BASIS_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 통과 | APR-POSITION-APPROVAL-001 | POSITION_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 2건 승계 |
| 실패 | Orca 관문 gate-7f1 | 실행 화면과 승인 기록이 다름 — 사건 승인 기록이 기준. 동기화 문제 보고 |

합계: 실패 1 · 주의 0 · 미검증 0 · 통과 2 → 전체 실패
(종료코드 1)
```
→ 실행 화면 관문(no)과 사건 승인 기록(승인)이 다름 — 사건 승인 기록이 기준, 후속 작업 보류·동기화 보고.

## B-7 구술심리 준비 — 원본 부족이면 needs_input

```
$ python tools/result_check.py <사건 작업장> tasks/DEMO-TASK-TR-003.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 주의 | 부족 보고 | needs_input — 보완 요청 필요: DEMO-EV-005 가상 기일 통지 원본, 상대방 제출 증거 목록 |
| 통과 | 산출물 해시 | hearing-qa.md |
| 미검증 | 자체 검사 | 미검증(통과로 보지 않음): 증거 목록 대조 |
| 주의 | 다음 처리 | 부분 결과 보존 — 보완 요청 뒤 새 attempt |

합계: 실패 0 · 주의 2 · 미검증 1 · 통과 2 → 전체 주의
(종료코드 0)
```
→ 부분 결과는 보존하고 상위 계층이 자료 보완 요청. 보완 뒤 새 attempt.

## B-8 실행 상태 불명 — 끊긴 연결 뒤 재시도 보류

```
$ python tools/run_adapter.py dispatch <사건 작업장> tasks/DEMO-TASK-TR-003.json --mode desktop-cards --roles <사건 작업장>/config/roles.json
보류: 이전 실행이 시작됐는지 확정할 수 없음(unknown) — 사람이 확인해 event --type reconciled 기록 후 재시도
중복 방지 키: 2500ab5fdfd0bbbf
(종료코드 1)
```
```
$ python tools/run_adapter.py state <사건 작업장>
4380d2f5c85f6eeb  done       DEMO-TASK-TR-001 attempt-002 (two-cli)
cce0f472ca56741d  done       DEMO-TASK-TR-002 attempt-001 (two-cli)
2500ab5fdfd0bbbf  unknown    DEMO-TASK-TR-003 attempt-001 (desktop-cards)
(종료코드 0)
```

## B-9 Orca 명령안 — 설치본 안내에서 찾은 기능만으로

```
$ python tools/run_adapter.py probe config/orca-help-samples/documented-2026-12-10.txt --out <임시>/caps-documented-2026-12-10.json
실행 프로필: task-then-worker
  create_run             확인
  register_task          확인
  dispatch_by_task       확인
  dispatch_by_spec_file  미확인
  receive_events         확인
  wait                   확인
  send_followup          확인
  read_worker            확인
  gate                   확인
  cancel                 확인
(종료코드 0)
```
```
$ python tools/run_adapter.py plan <사건 작업장> tasks/DEMO-TASK-TR-001.json --caps <임시>/caps-documented-2026-12-10.json
# Orca 명령안 (실행하지 않음)
orca orchestration run-create --objective "DEMO-MATTER-001 I-002 구성 대비 반박안과 근거 연결"
orca orchestration task-create --spec "tasks/DEMO-TASK-TR-001.json 작업지시서를 읽고 work/DEMO-TASK-TR-001/attempt-002에만 쓴다" --task-title "DEMO-TASK-TR-001"
orca orchestration worker-start --task <위에서 받은 taskId> --worktree current --agent claude
orca orchestration check --run <runId> --wait
orca orchestration gate-create --task <taskId> --question "검수 후 다음 단계 진행?" --options '["진행","보완","중단"]'

- 관문 결과는 approvals/ 기록과 대조(approval_check.py --orca-gates). 사건 승인 기록이 기준
- 이 명령안은 실행하지 않았음. 설치본의 `orca skills get orchestration --full`로 옵션을 확인한 뒤 사람이 실행
(종료코드 0)
```
```
$ python tools/run_adapter.py probe config/orca-help-samples/legacy-spec-file.txt --out <임시>/caps-legacy-spec-file.json
실행 프로필: spec-file
  create_run             확인
  register_task          미확인
  dispatch_by_task       미확인
  dispatch_by_spec_file  확인
  receive_events         미확인
  wait                   미확인
  send_followup          미확인
  read_worker            미확인
  gate                   확인
  cancel                 미확인
(종료코드 0)
```
```
$ python tools/run_adapter.py plan <사건 작업장> tasks/DEMO-TASK-TR-001.json --caps <임시>/caps-legacy-spec-file.json
# Orca 명령안 (실행하지 않음)
orca orchestration run-create --objective "DEMO-MATTER-001 I-002 구성 대비 반박안과 근거 연결"
orca orchestration worker-start --spec-file tasks/DEMO-TASK-TR-001.json --task-title "DEMO-TASK-TR-001" --worktree current --agent claude
orca orchestration gate-create --task <taskId> --question "검수 후 다음 단계 진행?" --options '["진행","보완","중단"]'

- spec-file 형식은 2026-12-10 공식 문서에 없음 — 설치본 안내로 다시 확인
- 이벤트 수신 명령 미확인 — 사람이 완료를 확인
- 관문 결과는 approvals/ 기록과 대조(approval_check.py --orca-gates). 사건 승인 기록이 기준
- 이 명령안은 실행하지 않았음. 설치본의 `orca skills get orchestration --full`로 옵션을 확인한 뒤 사람이 실행
(종료코드 0)
```
```
$ python tools/run_adapter.py probe config/orca-help-samples/unknown.txt --out <임시>/caps-unknown.json
실행 프로필: unknown
  create_run             미확인
  register_task          미확인
  dispatch_by_task       미확인
  dispatch_by_spec_file  미확인
  receive_events         미확인
  wait                   미확인
  send_followup          미확인
  read_worker            미확인
  gate                   미확인
  cancel                 미확인
(종료코드 1)
```
```
$ python tools/run_adapter.py plan <사건 작업장> tasks/DEMO-TASK-TR-001.json --caps <임시>/caps-unknown.json
명령안 없음: 설치본에서 작업 등록·워커 시작 명령을 확인하지 못함 — 명령을 추측하지 않고 수동 모드로 진행
(종료코드 1)
```
