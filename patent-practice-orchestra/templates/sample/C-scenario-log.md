# 시나리오 C — 선행조사 필요 → 공개 조사 승인 → 조사·대응표 → 상위 쟁점 반영

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## C-1 반출 후보 v0 — 내부 문장·사건 식별어가 섞임

```
$ python tools/transfer_gate.py export <사건 작업장> public-transfer/outbox/search-request.md --public-root <공개 작업장>
# 공개 조사 반출 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 실패 | 반출 승인 | 이 파일에 대한 PUBLIC_SCOPE_RELEASE 없음 |
| 실패 | 반출 내용 | 2줄: 사건 식별어·당사자·내부 용어 |
| 실패 | 반출 내용 | 2줄: 전략·내부 표지어 |
| 실패 | 반출 내용 | 4줄: 사건 식별어·당사자·내부 용어 |
| 실패 | 반출 내용 | 4줄: 내부 기록과 겹치는 구절 |
| 실패 | 반출 내용 | 5줄: 내부 식별자 |
| 실패 | 반출 내용 | 5줄: 전략·내부 표지어 |
| 미검증 | 조합 노출 | 공개정보끼리의 조합이 사건 전략을 드러내는지는 사람이 검토(도구로 판정 불가) |

합계: 실패 7 · 주의 0 · 미검증 1 · 통과 0 → 전체 실패
(종료코드 1)
```
→ 걸린 줄과 유형만 보고(문구는 다시 적지 않음). 승인도 없어 반출 불가.

## C-2 반출 후보 v1 — 공개정보만, 사람 승인 뒤 승인된 바이트로 반출

```
$ python tools/transfer_gate.py export <사건 작업장> public-transfer/outbox/search-request.md --public-root <공개 작업장>
# 공개 조사 반출 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 실패 | 반출 승인 | 이 파일에 대한 PUBLIC_SCOPE_RELEASE 없음 |
| 통과 | 반출 내용 | 사건 식별어·내부 식별자·내부 기록 겹침 없음 |
| 미검증 | 조합 노출 | 공개정보끼리의 조합이 사건 전략을 드러내는지는 사람이 검토(도구로 판정 불가) |

합계: 실패 1 · 주의 0 · 미검증 1 · 통과 1 → 전체 실패
(종료코드 1)
```
```
$ python tools/approval_check.py record <사건 작업장> --type PUBLIC_SCOPE_RELEASE --decision approved --actor HUMAN-01 --artifact public-transfer/outbox/search-request.md --snapshot DEMO-SNAPSHOT-001 --condition "검색어 확대 시 새 승인"
승인 기록: approvals/APR-PUBLIC-SCOPE-RELEASE-001.json (PUBLIC_SCOPE_RELEASE · approved)
(종료코드 0)
```
```
$ python tools/transfer_gate.py export <사건 작업장> public-transfer/outbox/search-request.md --public-root <공개 작업장>
# 공개 조사 반출 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 반출 승인 | APR-PUBLIC-SCOPE-RELEASE-001 |
| 통과 | 반출 내용 | 사건 식별어·내부 식별자·내부 기록 겹침 없음 |
| 미검증 | 조합 노출 | 공개정보끼리의 조합이 사건 전략을 드러내는지는 사람이 검토(도구로 판정 불가) |
| 통과 | 반출 | 공개 작업 ID PUB-dd98a8e6 생성 — 사건 ID는 공개 쪽에 남기지 않음(대응표는 사건 작업장 jobs.csv) |

합계: 실패 0 · 주의 0 · 미검증 1 · 통과 3 → 전체 미검증
(종료코드 0)
```
→ 공개 작업 ID는 무작위. 사건 ID와의 대응은 사건 작업장 public-transfer/jobs.csv에만 있습니다.

## C-3 조사 모듈 작업지시서 — 외부 검색 조건

```
$ python tools/contract_check.py <사건 작업장> tasks/DEMO-TASK-RS-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-001 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 선행 승인 | APR-BASIS-APPROVAL-001 (BASIS_APPROVAL) 유효 |
| 통과 | 선행 승인 | APR-PUBLIC-SCOPE-RELEASE-001 (PUBLIC_SCOPE_RELEASE) 유효 |
| 통과 | 쓰기 범위 | work/DEMO-TASK-RS-001/attempt-001 |
| 통과 | 외부 검색 | 승인된 공개 묶음만 읽는 공개 조사 |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 7 → 전체 통과
중복 실행 방지 키: 0b5cb1e1b549f3be
(종료코드 0)
```

## C-4 조사 중 검색어를 넓히려면 — 승인 뒤 바뀐 후보는 반출 불가

```
$ python tools/transfer_gate.py export <사건 작업장> public-transfer/outbox/search-request.md --public-root <공개 작업장>
# 공개 조사 반출 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 실패 | 반출 승인 | 승인 뒤 파일이 바뀜 — 승인된 바이트만 반출 |
| 통과 | 반출 내용 | 사건 식별어·내부 식별자·내부 기록 겹침 없음 |
| 미검증 | 조합 노출 | 공개정보끼리의 조합이 사건 전략을 드러내는지는 사람이 검토(도구로 판정 불가) |

합계: 실패 1 · 주의 0 · 미검증 1 · 통과 1 → 전체 실패
(종료코드 1)
```
→ 확대는 새 PUBLIC_SCOPE_RELEASE로. (시범은 원래 v1로 되돌리고 진행)

## C-5 공개 조사 결과 반입 — 출처 형식, 요약과 원문 확인 구별

```
$ python tools/transfer_gate.py import <사건 작업장> <사건 작업장>/../public-result-v0.csv --job PUB-dd98a8e6
# 공개 조사 반입 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 1행 | 원문 확인 · 위치 기록 |
| 실패 | 2행 | 빈 항목: pub_date, locator |

합계: 실패 1 · 주의 0 · 미검증 0 · 통과 1 → 전체 실패
(종료코드 1)
```
```
$ python tools/transfer_gate.py import <사건 작업장> <사건 작업장>/../public-result-v1.csv --job PUB-dd98a8e6
# 공개 조사 반입 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 1행 | 원문 확인 · 위치 기록 |
| 주의 | 2행 | 검색 결과 요약만 — 원문 확인 전에는 근거로 쓰지 않음 |
| 미검증 | 3행 | 원문 접근 못 함 — '미개시'가 아니라 '미확인' |
| 통과 | 4행 | 원문 확인 · 위치 기록 |
| 주의 | 4행 | 외부 자료 안에 지시문 흔적 — 실행하지 않음, 자료로만 취급 |
| 통과 | 반입 | derived/public-import/PUB-dd98a8e6.csv — 원본 아닌 파생자료, 적용 타당성은 별도 검토 |

합계: 실패 0 · 주의 2 · 미검증 1 · 통과 3 → 전체 주의
(종료코드 0)
```
→ DEMO-PUB-003은 '미개시'가 아니라 '미확인'. DEMO-PUB-002는 원문 확인 전까지 근거로 쓰지 않음.

## C-6 대응표 확정 승인 → 구성요소 경계가 바뀌면

```
$ python tools/approval_check.py record <사건 작업장> --type ANALYSIS_REPORT_RELEASE --decision approved --actor HUMAN-01 --artifact artifacts/research-map-v1.md --snapshot DEMO-SNAPSHOT-001
승인 기록: approvals/APR-ANALYSIS-REPORT-RELEASE-001.json (ANALYSIS_REPORT_RELEASE · approved)
(종료코드 0)
```
```
$ python tools/approval_check.py status <사건 작업장> --changed E-03
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | APR-ANALYSIS-REPORT-RELEASE-001 | ANALYSIS_REPORT_RELEASE · valid · 승인 당시 내용과 같음 |
| 통과 | APR-BASIS-APPROVAL-001 | BASIS_APPROVAL · valid · 승인 당시 내용과 같음 · 미확인 1건 승계 |
| 통과 | APR-PUBLIC-SCOPE-RELEASE-001 | PUBLIC_SCOPE_RELEASE · valid · 승인 당시 내용과 같음 |
| 주의 | 영향 범위 | E-03 → 영향 1개: ART-RESEARCH-MAP |
| 주의 | ART-RESEARCH-MAP | 입력 변경됨(stale) — 다시 검토: artifacts/research-map-v1.md |
| 실패 | APR-ANALYSIS-REPORT-RELEASE-001 | 기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요 |

합계: 실패 1 · 주의 2 · 미검증 0 · 통과 3 → 전체 실패
(종료코드 1)
```
→ 조사 워커는 구성요소를 바꾸지 않습니다. 상위 계층이 E-03 경계 변경을 BASIS_APPROVAL로 다시 받은 뒤 대응표를 재평가합니다.
