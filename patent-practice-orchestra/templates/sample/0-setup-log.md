# 시나리오 0 — 사건 작업장 만들기(설치) → 접수 → S1 기술 이해 → 기준 승인 → S2 의뢰

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## 0-1 패키지 폴더에서 사건 작업장 만들기 — 풀기만 해서는 생기지 않음

```
$ python tools/new_matter.py <사건 작업장> --matter-id M-DEMO-002 --public-root <공개 작업장>
사건 작업장을 만들고 패키지를 설치했습니다: <사건 작업장>
다음 순서:
  1) 원본 기록을 record/originals/ 에, 사내 메모를 record/internal/ 에 넣기
  2) config/roles.json 의 서비스 이름을 matter.json policy_profile 과 맞추기
  3) 이 폴더에서 Claude Code(또는 Codex)를 켜고 prompts/02-사건정보-채우기.md 붙여 넣기
  4) python tools/workspace_preflight.py . --roles config/roles.json  → 실패 0 확인
공개 조사 작업장 루트: <공개 작업장> (사건 ID 없음)
(종료코드 0)
```
만들어진 맨 위 항목: .agents · .claude · AGENTS.md · CLAUDE.md · WORKSPACE.json · approvals · artifacts · audit · case · config · decisions · derived · policies · prompts · public-transfer · record · releases · reviews · schemas · snapshots · tasks · tools · work

## 0-2 기록 넣기와 접수 전 점검 — <채우기> 칸·허용 서비스가 비어 있음

```
$ python tools/workspace_preflight.py <사건 작업장> --roles <사건 작업장>/config/roles.json
# 작업장 시작 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 작업장 표지 | 사건 작업장 |
| 통과 | matter.json | 스키마 통과 |
| 주의 | matter.json | 아직 채우지 않은 칸(<채우기…>)이 있음 — 프롬프트 02로 채우기 |
| 통과 | 필수 폴더 | 12개 모두 있음 |
| 통과 | Git 경계 | 작업장과 상위 폴더 어디에도 저장소 없음 |
| 통과 | 경로 탈출 | 작업장 밖을 가리키는 링크 없음 |
| 주의 | 기한 | 기한이 하나도 없음 — 접수(prompts/02)에서 출처와 함께 채우기 |
| 실패 | 허용 서비스 | 사건 정책과 맞지 않는 배정: coordinator→WRITER_A(approved-internal-1), argument_author→WRITER_A(approved-internal-1), argument_author→WRITER_A2(approved-internal-1), evidence_checker→CHECKER_B(approved-internal-2), evidence_checker→WRITER_A2(approved-internal-1), opposing_reviewer→CHECKER_B(approved-internal-2), opposing_reviewer→WRITER_A2(approved-internal-1), public_researcher→RESEARCH_P(public-search-sandbox) |

합계: 실패 1 · 주의 2 · 미검증 0 · 통과 5 → 전체 실패
(종료코드 1)
```
→ prompts/02로 코디네이터가 사람에게 물어 matter.json을 채웁니다(접수 단계만 case/ 직접 기록).
(접수 내용을 채움 — 합성 값: 사건 정보·청구항 1·기한 1건)
```
$ python tools/workspace_preflight.py <사건 작업장> --roles <사건 작업장>/config/roles.json
# 작업장 시작 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 작업장 표지 | 사건 작업장 |
| 통과 | matter.json | 스키마 통과 |
| 통과 | 필수 폴더 | 12개 모두 있음 |
| 통과 | Git 경계 | 작업장과 상위 폴더 어디에도 저장소 없음 |
| 통과 | 경로 탈출 | 작업장 밖을 가리키는 링크 없음 |
| 통과 | 기한 | 1건 출처·확인자 있음 |
| 통과 | 허용 서비스 | 사건 자료 역할은 내부 허용 서비스, 공개 조사 역할은 공개 전용 서비스만 |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 7 → 전체 통과
(종료코드 0)
```

## 0-3 S1 작업지시서 — 스냅샷 자동, 승인 필요 없음

```
$ python tools/new_task.py <사건 작업장> understand
작업지시서: tasks/T-UND-001.json (T-UND-001 · attempt-001 · patent-matter-orchestra · WRITER_A)
다음: python tools/contract_check.py . tasks/T-UND-001.json --roles config/roles.json
(종료코드 0)
```
```
$ python tools/contract_check.py <사건 작업장> tasks/T-UND-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | (쟁점 없음) |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 쓰기 범위 | work/T-UND-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 5 → 전체 통과
중복 실행 방지 키: 74bad7ff90a86630
(종료코드 0)
```
```
$ python tools/run_adapter.py dispatch <사건 작업장> tasks/T-UND-001.json --mode two-cli --roles <사건 작업장>/config/roles.json
시작: 시작 기록 + 인계 카드 tasks/cards/T-UND-001-attempt-001.md
중복 방지 키: 74bad7ff90a86630
(종료코드 0)
```
→ tasks/cards/T-UND-001-attempt-001.md 를 작성 워커 창(claude)에 붙여 넣음(prompts/12).
```
$ python tools/run_adapter.py event <사건 작업장> --event-id EV-0001 --type done --task T-UND-001 --attempt attempt-001
반영: done T-UND-001 attempt-001 — 실행 완료 ≠ 검증 완료 → result_check.py로 결과물 점검
(종료코드 0)
```
```
$ python tools/result_check.py <사건 작업장> tasks/T-UND-001.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | understanding.md |
| 통과 | 산출물 해시 | elements-draft.csv |
| 미검증 | 자체 검사 | 미검증(통과로 보지 않음): 원본 시각 확인 |
| 통과 | 다음 처리 | 상위 검수 대기 — 자동 채택하지 않음 |

합계: 실패 0 · 주의 0 · 미검증 1 · 통과 5 → 전체 미검증
(종료코드 0)
```
```
$ python tools/new_task.py <사건 작업장> understand-check --depends T-UND-001
작업지시서: tasks/T-UNDCHK-001.json (T-UNDCHK-001 · attempt-001 · patent-matter-orchestra · CHECKER_B)
다음: python tools/contract_check.py . tasks/T-UNDCHK-001.json --roles config/roles.json
(종료코드 0)
```
→ 대조 워커는 다른 모델 계열(CHECKER_B)이 자동 배정됩니다.

## 0-4 사람: 초안 반영과 BASIS_APPROVAL → S2 의뢰 가능

```
$ python tools/apply_draft.py <사건 작업장> work/T-UND-001/attempt-001/elements-draft.csv case/elements.csv --actor HUMAN-01
반영: work/T-UND-001/attempt-001/elements-draft.csv → case/elements.csv (기록 audit/data-changes.jsonl)
다음: 사람이 이 파일에 대한 승인을 새로 기록하세요.
(종료코드 0)
```
→ 사람이 분해 초안을 확인한 뒤 사건 데이터에 반영(변경 전 파일은 audit/backup/).
```
$ python tools/new_task.py <사건 작업장> questions
작업지시서: tasks/T-QST-001.json (T-QST-001 · attempt-001 · patent-matter-orchestra · WRITER_A)
다음: python tools/contract_check.py . tasks/T-QST-001.json --roles config/roles.json
(종료코드 0)
```
```
$ python tools/contract_check.py <사건 작업장> tasks/T-QST-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | (쟁점 없음) |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 실패 | 선행 승인 | BASIS_APPROVAL 없음 — 사람 결정 전에는 시작하지 않음 |
| 통과 | 쓰기 범위 | work/T-QST-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 1 · 주의 0 · 미검증 0 · 통과 5 → 전체 실패
중복 실행 방지 키: ff6d5247343d2688
(종료코드 1)
```
→ 기준 승인 전이라 시작하지 않음.
```
$ python tools/approval_check.py record <사건 작업장> --type BASIS_APPROVAL --decision approved --actor HUMAN-01 --artifact case/claims.csv --artifact case/elements.csv --snapshot SNAP-T-UND-001-A1
승인 기록: approvals/APR-BASIS-APPROVAL-001.json (BASIS_APPROVAL · approved)
(종료코드 0)
```
```
$ python tools/contract_check.py <사건 작업장> tasks/T-QST-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | (쟁점 없음) |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 선행 승인 | APR-BASIS-APPROVAL-001 (BASIS_APPROVAL) 유효 |
| 통과 | 쓰기 범위 | work/T-QST-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 6 → 전체 통과
중복 실행 방지 키: ff6d5247343d2688
(종료코드 0)
```
→ 작업지시서에는 승인 '종류'가 적혀 있고, 시작할 때 유효한 최신 승인을 찾습니다.
