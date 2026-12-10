# 시나리오 A — 기술 이해 → 엔지니어 확인 → 요지서 → 대리인 서면 검수

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## A-1 시작 점검 — 템플릿 저장소 안에서 열면 막힘

```
$ python tools/workspace_preflight.py <템플릿 저장소>/examples/DEMO-MATTER-001 --roles <템플릿 저장소>/examples/DEMO-MATTER-001/config/roles.json
# 작업장 시작 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 작업장 표지 | 사건 작업장 |
| 통과 | matter.json | 스키마 통과 |
| 통과 | 필수 폴더 | 12개 모두 있음 |
| 실패 | Git 경계 | 상위 폴더(작업장 밖)의 Git 저장소 안에 있음 — git_policy=none. 저장소 밖 독립 폴더로 옮기세요 |
| 통과 | 경로 탈출 | 작업장 밖을 가리키는 링크 없음 |
| 통과 | 기한 | 3건 출처·확인자 있음 |
| 통과 | 허용 서비스 | 사건 자료 역할은 내부 허용 서비스, 공개 조사 역할은 공개 전용 서비스만 |

합계: 실패 1 · 주의 0 · 미검증 0 · 통과 6 → 전체 실패
(종료코드 1)
```
→ 예시 폴더를 저장소 안에서 그대로 쓰면 '상위 Git'으로 실패합니다. 사건은 저장소 밖 독립 폴더에서 엽니다.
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
| 통과 | 기한 | 3건 출처·확인자 있음 |
| 통과 | 허용 서비스 | 사건 자료 역할은 내부 허용 서비스, 공개 조사 역할은 공개 전용 서비스만 |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 7 → 전체 통과
(종료코드 0)
```
→ 독립 폴더로 옮기면 통과.

## A-2 기술 이해 → BASIS_APPROVAL (기준 청구항·구성요소·핵심 해석)

```
$ python tools/snapshot.py <사건 작업장> --id DEMO-SNAPSHOT-001 case/claims.csv case/elements.csv case/issues.csv case/facts.csv record/originals/DEMO-EV-001.txt record/originals/DEMO-EV-002.txt record/originals/DEMO-EV-003.txt record/originals/DEMO-EV-004.txt
스냅샷: snapshots/DEMO-SNAPSHOT-001/manifest.json (8개 파일)
(종료코드 0)
```
```
$ python tools/approval_check.py record <사건 작업장> --type BASIS_APPROVAL --decision approved_with_conditions --actor HUMAN-01 --artifact case/claims.csv --artifact case/elements.csv --artifact case/issues.csv --snapshot DEMO-SNAPSHOT-001 --condition "I-001 해석은 잠정 — 공개 조사 뒤 재검토" --unresolved "I-001 감지 방식 범위"
승인 기록: approvals/APR-BASIS-APPROVAL-001.json (BASIS_APPROVAL · approved_with_conditions)
(종료코드 0)
```
→ 사람(HUMAN-01) 결정을 시범 스크립트가 대신 입력. 실제로는 승인 화면 또는 사람이 확인한 파일로 기록.

## A-3 엔지니어 질문지 — 승인 보류 → 고친 뒤 승인

```
$ python tools/approval_check.py record <사건 작업장> --type QUESTION_RELEASE --decision hold --actor HUMAN-01 --artifact case/questions.csv --snapshot DEMO-SNAPSHOT-001 --unresolved "Q-002가 법적 판단(균등 여부)을 묻는 표현 — 사실만 묻게 고칠 것"
승인 기록: approvals/APR-QUESTION-RELEASE-001.json (QUESTION_RELEASE · hold)
(종료코드 0)
```
```
$ python tools/approval_check.py status <사건 작업장>
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | APR-BASIS-APPROVAL-001 | BASIS_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 주의 | APR-QUESTION-RELEASE-001 | QUESTION_RELEASE · not_approved · 결정: hold · 미확인 1건 승계 |

합계: 실패 0 · 주의 1 · 미검증 0 · 통과 1 → 전체 주의
(종료코드 0)
```
→ 보류는 '주의'. 질문지는 발송하지 않고 S2로 되돌아갑니다.
```
$ python tools/approval_check.py record <사건 작업장> --type QUESTION_RELEASE --decision approved --actor HUMAN-01 --artifact case/questions.csv --snapshot DEMO-SNAPSHOT-001 --supersedes APR-QUESTION-RELEASE-001
승인 기록: approvals/APR-QUESTION-RELEASE-002.json (QUESTION_RELEASE · approved)
(종료코드 0)
```
→ 승인은 '질문지 v2와 수신 범위'에 한정. 실제 발송은 별도 지시(이 키트는 보내지 않음).

## A-4 답변 반영 → 주장 선택·요지서 승인

답변 현황(합성): ANS-001 확인(DEMO-EV-003), ANS-002 엔지니어 추정, Q-002 미회신. F-001은 engineer_estimate로 남기고 V-004(원본 시각 확인)는 미검증.
```
$ python tools/approval_check.py record <사건 작업장> --type POSITION_APPROVAL --decision approved_with_conditions --actor HUMAN-01 --artifact case/assertions.csv --snapshot DEMO-SNAPSHOT-001 --condition "A-001 주위적 후보·A-003 예비적 후보·A-004 주위적 후보" --unresolved "ANS-002 추정 — A-003 근거 보강 전 보류 가능"
승인 기록: approvals/APR-POSITION-APPROVAL-001.json (POSITION_APPROVAL · approved_with_conditions)
(종료코드 0)
```
```
$ python tools/approval_check.py record <사건 작업장> --type COUNSEL_BRIEF_RELEASE --decision approved_with_conditions --actor HUMAN-01 --artifact artifacts/brief-v1.md --snapshot DEMO-SNAPSHOT-001 --unresolved "Q-002 미회신" --unresolved "V-004 원본 시각 확인 전"
승인 기록: approvals/APR-COUNSEL-BRIEF-RELEASE-001.json (COUNSEL_BRIEF_RELEASE · approved_with_conditions)
(종료코드 0)
```

## A-5 승인 뒤 요지서를 고치면 — 그 승인으로는 전달 불가

```
$ python tools/approval_check.py status <사건 작업장>
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | APR-BASIS-APPROVAL-001 | BASIS_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 실패 | APR-COUNSEL-BRIEF-RELEASE-001 | COUNSEL_BRIEF_RELEASE · stale · 승인 뒤 내용이 바뀜: artifacts/brief-v1.md · 미확인 2건 승계 |
| 통과 | APR-POSITION-APPROVAL-001 | POSITION_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 통과 | APR-QUESTION-RELEASE-001 | 대체됨(기록 보존) |
| 통과 | APR-QUESTION-RELEASE-002 | QUESTION_RELEASE · valid · 승인 당시 내용과 같음 |

합계: 실패 1 · 주의 0 · 미검증 0 · 통과 4 → 전체 실패
(종료코드 1)
```
→ 한 줄 추가도 해시가 바뀌어 '실패(stale)'. 전문 검토 뒤 새 승인을 받습니다.
```
$ python tools/approval_check.py record <사건 작업장> --type COUNSEL_BRIEF_RELEASE --decision approved_with_conditions --actor HUMAN-01 --artifact artifacts/brief-v1.md --snapshot DEMO-SNAPSHOT-001 --supersedes APR-COUNSEL-BRIEF-RELEASE-001 --unresolved "Q-002 미회신" --unresolved "V-004 원본 시각 확인 전"
승인 기록: approvals/APR-COUNSEL-BRIEF-RELEASE-002.json (COUNSEL_BRIEF_RELEASE · approved_with_conditions)
(종료코드 0)
```

## A-6 대리인 서면 검수 → 회신 승인

```
$ python tools/approval_check.py record <사건 작업장> --type REVIEW_REPLY_RELEASE --decision approved --actor HUMAN-01 --artifact artifacts/review-v1.md --snapshot DEMO-SNAPSHOT-001
승인 기록: approvals/APR-REVIEW-REPLY-RELEASE-001.json (REVIEW_REPLY_RELEASE · approved)
(종료코드 0)
```
→ 회신 문안 승인까지. 실제 회신 발송은 별도 명시 지시가 있을 때 사람이 합니다.

## A-7 기준 청구항이 바뀌면 (가상 정정으로 CLAIM-001 v2)

```
$ python tools/approval_check.py status <사건 작업장> --changed CLAIM-001@v1
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 실패 | APR-BASIS-APPROVAL-001 | BASIS_APPROVAL · stale · 승인 뒤 내용이 바뀜: case/claims.csv · 미확인 1건 승계 |
| 통과 | APR-COUNSEL-BRIEF-RELEASE-001 | 대체됨(기록 보존) |
| 통과 | APR-COUNSEL-BRIEF-RELEASE-002 | COUNSEL_BRIEF_RELEASE · valid · 승인 당시 내용과 같음 · 미확인 2건 승계 |
| 통과 | APR-POSITION-APPROVAL-001 | POSITION_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 통과 | APR-QUESTION-RELEASE-001 | 대체됨(기록 보존) |
| 통과 | APR-QUESTION-RELEASE-002 | QUESTION_RELEASE · valid · 승인 당시 내용과 같음 |
| 통과 | APR-REVIEW-REPLY-RELEASE-001 | REVIEW_REPLY_RELEASE · valid · 승인 당시 내용과 같음 |
| 주의 | 영향 범위 | CLAIM-001@v1 → 영향 25개: A-001, A-003, A-004, ANS-001, ANS-002, ART-ASSERTIONS, ART-BRIEF, ART-ELEMENTS, ART-QUESTIONS, ART-RESEARCH-MAP, ART-REVIEW, ART-TR-ARG, E-01, E-02, E-03, E-04, E-05, F-001, I-001, I-002, I-003, I-004, Q-001, Q-002, Q-003 |
| 주의 | ART-ELEMENTS | 입력 변경됨(stale) — 다시 검토: case/elements.csv |
| 주의 | ART-QUESTIONS | 입력 변경됨(stale) — 다시 검토: case/questions.csv |
| 주의 | ART-ASSERTIONS | 입력 변경됨(stale) — 다시 검토: case/assertions.csv |
| 주의 | ART-BRIEF | 입력 변경됨(stale) — 다시 검토: artifacts/brief-v1.md |
| 주의 | ART-TR-ARG | 입력 변경됨(stale) — 다시 검토: work/DEMO-TASK-TR-001/attempt-002/argument.md |
| 주의 | ART-RESEARCH-MAP | 입력 변경됨(stale) — 다시 검토: artifacts/research-map-v1.md |
| 주의 | ART-REVIEW | 입력 변경됨(stale) — 다시 검토: artifacts/review-v1.md |
| 실패 | APR-BASIS-APPROVAL-001 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |
| 실패 | APR-COUNSEL-BRIEF-RELEASE-002 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |
| 실패 | APR-POSITION-APPROVAL-001 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |
| 실패 | APR-QUESTION-RELEASE-002 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |
| 실패 | APR-REVIEW-REPLY-RELEASE-001 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |

합계: 실패 6 · 주의 8 · 미검증 0 · 통과 6 → 전체 실패
(종료코드 1)
```
→ 되돌아가는 곳: S1 기술 이해(구성요소 재확인) → 영향받은 질문·주장·요지서 재검토 → 해당 승인 재취득. 과거 승인은 지우지 않습니다.
