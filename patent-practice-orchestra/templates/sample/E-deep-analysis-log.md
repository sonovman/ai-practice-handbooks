# 시나리오 E — 정밀 분석: 묻기 → '필요' 기록 → 청구범위 정밀 해석(31편) → 발명의 본질 분석(32편)

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## E-1 S1 기술 이해 중 — 코디네이터가 신호를 보고 물을지 판단

```
$ python tools/deep_analysis.py suggest <사건 작업장> --stage understand
# 정밀 분석 — 물어볼지 판단

| 결과 | 항목 | 설명 |
|---|---|---|
| 주의 | 청구범위 정밀 해석 | 물어보기 권장 — 신호 4개 |
| 주의 |   신호 | E-02 '탱크 안의 수위를 감지하는 수위 감지부' — 기능으로 표현된 구성(기능식 표현): 명세서에 적힌 구조로 좁아지는지 확인 |
| 주의 |   신호 | E-04 '설정 수위에 이르면 지연 시간 뒤 급수 밸브를 닫는 제어부' — 기능으로 표현된 구성(기능식 표현): 명세서에 적힌 구조로 좁아지는지 확인 |
| 주의 |   신호 | I-001 해석 쟁점: E-02 수위 감지부가 부력식에 한정되는가, 전극식도 포함하는가 |
| 주의 |   신호 | PS-001 종전 진술이 쟁점 I-004에 걸림 — 같은 말을 같은 뜻으로 써야 함 |
| 주의 |   질문 | 청구범위 정밀 해석이 필요합니까? 필요하다고 하시면 31편 청구범위 해석 절차(다툼 있는 용어 고르기 → 명세서·도면·출원경과 순서로 근거 찾기 → 기능식·수치 같은 특수 형식 점검 → 해석표 JSON과 자동 점검 → 구성요소 표에 반영)를 별도 작업으로 진행하겠습니다. 시간이 더 들지만, 해석이 결론을 가를 때 근거가 남습니다. |
| 주의 | 발명의 본질 심층 분석 | 물어보기 권장 — 신호 3개 |
| 주의 |   신호 | I-004 균등 쟁점: DEMO-P01의 체크 구조가 E-05와 같거나 균등한가 |
| 주의 |   신호 | PS-001 종전 진술 — 스스로 좁힌 범위(의식적 제외)인지 확인 |
| 주의 |   신호 | 절차가 scope_confirmation_trial — 확인대상발명과 특허발명의 차이가 '본질적인가'가 결론을 가를 수 있음 |
| 주의 |   질문 | 발명의 본질(이 발명이 문제를 푸는 핵심 원리와, 빠지면 발명이 아닌 핵심 구성)을 심층 분석할 필요가 있습니까? 필요하다고 하시면 32편 회피설계 판단 절차(모든 독립항 나열 → 핵심·주변 한정 구분 → 확인대상발명의 차이를 변경안으로 기술 → 문언·균등 제한 법리·균등 판단 순 평가 → 보고)를 별도 작업으로 진행하겠습니다. |

합계: 실패 0 · 주의 11 · 미검증 0 · 통과 0 → 전체 주의
답을 받으면: python tools/deep_analysis.py record . --kind <종류> --answer yes|no --by <사람> --quote "<답 그대로>"
(종료코드 0)
```
→ 코디네이터는 '주의' 줄의 질문 문장을 사용자에게 그대로 묻습니다. 판단·질문은 코디네이터, 답은 사람.

## E-2 답을 받기 전에는 작업지시서를 만들지 않음

```
$ python tools/new_task.py <사건 작업장> construe
먼저 사용자에게 물어 답을 기록하세요: python tools/deep_analysis.py suggest . → record . --kind claim-construction --answer yes|no --by <사람> --quote "<답>"
(종료코드 1)
```

## E-3 사용자 답: 청구범위 정밀 해석 '필요', 발명의 본질은 '지금은 아님'

```
$ python tools/deep_analysis.py record <사건 작업장> --kind claim-construction --answer yes --by HUMAN-01 --quote "네, E-02와 E-04 해석이 결론을 가를 것 같으니 정밀하게 봐 주세요" --recorded-by coordinator --element E-02 --element E-04
기록: decisions/DEC-001.json (청구범위 정밀 해석 · yes · 범위 사건 전체)
다음: python tools/new_task.py . construe  (진행 순서는 prompts/16-청구범위-정밀해석.md)
(종료코드 0)
```
```
$ python tools/deep_analysis.py record <사건 작업장> --kind invention-essence --answer no --by HUMAN-01 --quote "본질 분석은 쟁점 정리 뒤에 다시 판단하겠습니다" --recorded-by coordinator
기록: decisions/DEC-002.json (발명의 본질 심층 분석 · no · 범위 사건 전체)
(종료코드 0)
```
```
$ python tools/new_task.py <사건 작업장> essence
사용자가 필요 없다고 답했습니다(DEC-002 · 본질 분석은 쟁점 정리 뒤에 다시 판단하겠습니다). 다시 하려면 사용자에게 다시 묻고 새로 기록하세요.
(종료코드 1)
```
→ '필요 없음' 답이 최신이면 만들지 않습니다.

## E-4 청구범위 정밀 해석 작업지시서 — 사건 데이터를 31편 원장 형식으로 바꿔 스냅샷에 넣음

```
$ python tools/new_task.py <사건 작업장> construe
작업지시서: tasks/T-CONS-001.json (T-CONS-001 · attempt-001 · patent-matter-orchestra · WRITER_A)
정밀 분석: 청구범위 정밀 해석 (사용자 결정 DEC-001) — 워커 절차는 prompts/16-청구범위-정밀해석.md
다음: python tools/contract_check.py . tasks/T-CONS-001.json --roles config/roles.json
(종료코드 0)
```
```
$ python tools/contract_check.py <사건 작업장> tasks/T-CONS-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | (쟁점 없음) |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 정밀 분석 결정 | DEC-001 사용자 답: “네, E-02와 E-04 해석이 결론을 가를 것 같으니 정밀하게 봐 주세요” |
| 통과 | 쓰기 범위 | work/T-CONS-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 6 → 전체 통과
중복 실행 방지 키: c6b4991bf68c6c31
(종료코드 0)
```
(합성 — 워커가 prompts/deep-claim-construction/01~04 절차로 construction.json을 씀)
```
$ python construe_check.py <사건 작업장>/work/T-CONS-001/attempt-001/construction.json
# 해석 점검 결과 — DEMO-PATENT-001 (합성) / kr_trial

- 기준: kr · 단계: trial
- 오류 0건 · 경고 0건

통과 — 방법론 결함을 찾지 못했습니다. (해석의 옳고 그름은 별도 판단)
(종료코드 0)
```
```
$ python apply_to_ledger.py <사건 작업장>/derived/T-CONS-001-ledger.json <사건 작업장>/work/T-CONS-001/attempt-001/construction.json --out <사건 작업장>/work/T-CONS-001/attempt-001/chart_construed.json --report <사건 작업장>/work/T-CONS-001/attempt-001/impact.md
# 해석 반영 영향 보고 — DEMO-PATENT-001 (합성)

| 원장 ID | 용어 | 상태 | 해석 | 확인할 점 |
|---|---|---|---|---|
| [E-02] | 수위 감지부 | 반영 | 탱크 안 수위를 감지하는 구성 일체 — 실시예의 부력식에 한정되지 않음(전극식 포함) |  |
| [E-04] | 지연 시간 뒤 급수 밸브를 닫는 제어부 | 반영 | 설정 수위 도달 시점부터 일정 시간이 지난 뒤 밸브를 닫도록 설계된 제어부(실시예의 2~5초로 한정되지 않음) |  |
| [E-05] | 역류 방지부 | 재검토 | 급수관으로의 역류를 막는 부재 — 관련 사건의 종전 진술상 급수 밸브와 별개 부재를 전제로 읽음 | 해석이 요구하는 조건의 근거가 대응 사실에 없음: 급수 밸브와 별개 부재임이 확인됨 |

재검토 1건 — 30편 `chart_lint.py`를 다시 돌리고, 표시된 행의 사실을 보강하거나 결론(충족/불충족)을 바꾸세요.
(종료코드 0)
```
```
$ python tools/result_check.py <사건 작업장> tasks/T-CONS-001.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | construction.json |
| 통과 | 산출물 해시 | construe-check.md |
| 통과 | 산출물 해시 | chart_construed.json |
| 통과 | 산출물 해시 | impact.md |
| 미검증 | 자체 검사 | 미검증(통과로 보지 않음): 원본 문단 시각 확인 |
| 통과 | 31편 해석 점검 | 오류 0 · 경고 0 |
| 주의 | 원장 반영 | 재검토 표시 행: E-05 — 사실 보강 또는 결론 재검토 |
| 통과 | 다음 처리 | 상위 검수 대기 — 자동 채택하지 않음 |

합계: 실패 0 · 주의 1 · 미검증 1 · 통과 8 → 전체 주의
(종료코드 0)
```
→ result_check가 31편 construe_check를 다시 돌리고, 원장에 '재검토'로 표시된 행을 알려 줍니다.
```
$ python tools/approval_check.py status <사건 작업장>
# 승인·영향 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 주의 | 정밀 분석 DEC-001 | 청구범위 정밀 해석 · T-CONS-001 결과 검수 대기 — 사람이 확인 뒤 apply_draft로 case/construction.json에 반영 |

합계: 실패 0 · 주의 1 · 미검증 0 · 통과 0 → 전체 주의
(종료코드 0)
```
→ 정밀 분석 결과가 있으니 BASIS_APPROVAL 전에 사람이 반영 여부를 판단합니다.
```
$ python tools/apply_draft.py <사건 작업장> work/T-CONS-001/attempt-001/construction.json case/construction.json --actor HUMAN-01
반영: work/T-CONS-001/attempt-001/construction.json → case/construction.json (기록 audit/data-changes.jsonl)
다음: 사람이 이 파일에 대한 승인을 새로 기록하세요.
(종료코드 0)
```
→ 사람이 해석표를 확인한 뒤 사건 데이터로 반영하고, BASIS_APPROVAL에 case/construction.json을 함께 묶습니다.

## E-5 쟁점 분석 중(I-004 균등) — 다시 묻기

```
$ python tools/deep_analysis.py suggest <사건 작업장> --stage issue --issue I-004
# 정밀 분석 — 물어볼지 판단

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 청구범위 정밀 해석 | 앞 단계(S1 기술 이해)에서 DEC-001 답: yes — 이 단계에서 다시 물을 수 있음(이미 한 결과로 충분하면 묻지 않음) |
| 주의 | 청구범위 정밀 해석 | 물어보기 권장 — 신호 1개 |
| 주의 |   신호 | PS-001 종전 진술이 쟁점 I-004에 걸림 — 같은 말을 같은 뜻으로 써야 함 |
| 주의 |   질문 | 청구범위 정밀 해석이 필요합니까? 필요하다고 하시면 31편 청구범위 해석 절차(다툼 있는 용어 고르기 → 명세서·도면·출원경과 순서로 근거 찾기 → 기능식·수치 같은 특수 형식 점검 → 해석표 JSON과 자동 점검 → 구성요소 표에 반영)를 별도 작업으로 진행하겠습니다. 시간이 더 들지만, 해석이 결론을 가를 때 근거가 남습니다. |
| 통과 | 발명의 본질 심층 분석 | 앞 단계(S1 기술 이해)에서 DEC-002 답: no — 이 단계에서 다시 물을 수 있음 |
| 주의 | 발명의 본질 심층 분석 | 물어보기 권장 — 신호 3개 |
| 주의 |   신호 | I-004 균등 쟁점: DEMO-P01의 체크 구조가 E-05와 같거나 균등한가 |
| 주의 |   신호 | PS-001 종전 진술 — 스스로 좁힌 범위(의식적 제외)인지 확인 |
| 주의 |   신호 | 절차가 scope_confirmation_trial — 확인대상발명과 특허발명의 차이가 '본질적인가'가 결론을 가를 수 있음 |
| 주의 |   질문 | 발명의 본질(이 발명이 문제를 푸는 핵심 원리와, 빠지면 발명이 아닌 핵심 구성)을 심층 분석할 필요가 있습니까? 필요하다고 하시면 32편 회피설계 판단 절차(모든 독립항 나열 → 핵심·주변 한정 구분 → 확인대상발명의 차이를 변경안으로 기술 → 문언·균등 제한 법리·균등 판단 순 평가 → 보고)를 별도 작업으로 진행하겠습니다. |

합계: 실패 0 · 주의 8 · 미검증 0 · 통과 2 → 전체 주의
답을 받으면: python tools/deep_analysis.py record . --kind <종류> --answer yes|no --by <사람> --quote "<답 그대로>"
(종료코드 0)
```
```
$ python tools/deep_analysis.py record <사건 작업장> --kind invention-essence --answer yes --by HUMAN-01 --quote "네, I-004는 발명의 본질을 깊게 봐야 합니다" --recorded-by coordinator --stage issue --issue I-004
기록: decisions/DEC-003.json (발명의 본질 심층 분석 · yes · 범위 I-004)
다음: python tools/new_task.py . essence --issue I-004  (진행 순서는 prompts/17-발명의-본질-심층분석.md)
(종료코드 0)
```
```
$ python tools/new_task.py <사건 작업장> essence --issue I-004 --depends T-CONS-001
작업지시서: tasks/T-ESS-001.json (T-ESS-001 · attempt-001 · patent-matter-orchestra · WRITER_A)
정밀 분석: 발명의 본질 심층 분석 (사용자 결정 DEC-003) — 워커 절차는 prompts/17-발명의-본질-심층분석.md
다음: python tools/contract_check.py . tasks/T-ESS-001.json --roles config/roles.json
(종료코드 0)
```
→ 앞 해석 작업의 chart_construed.json에서 해석 문장을 가져와 32편 입력 틀을 만듭니다.
```
$ python tools/contract_check.py <사건 작업장> tasks/T-ESS-001.json --roles <사건 작업장>/config/roles.json
# 작업지시서 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | task.schema.json 통과 |
| 통과 | 쟁점 | I-004 |
| 통과 | 입력 스냅샷 | 기록된 해시와 같음 |
| 통과 | 정밀 분석 결정 | DEC-003 사용자 답: “네, I-004는 발명의 본질을 깊게 봐야 합니다” |
| 통과 | 쓰기 범위 | work/T-ESS-001/attempt-001 |
| 통과 | 외부 검색 | 외부 검색 없음(approved_internal_analysis_only) |

합계: 실패 0 · 주의 0 · 미검증 0 · 통과 6 → 전체 통과
중복 실행 방지 키: 4ed57ccb5349e782
(종료코드 0)
```
```
$ python design_around_eval.py work/T-ESS-001/attempt-001/design_input.json --chart work/T-CONS-001/attempt-001/chart_construed.json --out work/T-ESS-001/attempt-001/da_report.md
# 회피설계안 위험 평가 — DEMO-PATENT-001

- 대상 제품: DEMO-P01 · 단계: 발명의 본질 분석(사건 대응)
- 규칙: 문언 → 균등 제한 법리(금반언·헌납·선행기술·형해화·기능 제거) → 균등 판단. 독립항마다 가장 낮은 위험의 회피 경로, 회피안 전체는 가장 높은 독립항 위험.

| 회피안 | 미국 | 한국 | 사업 메모 |
|---|---|---|---|
| O-TARGET DEMO-P01의 차이 구성 | **HIGH** | **HIGH** |  |

## O-TARGET DEMO-P01의 차이 구성
- **미국: HIGH**
  - 청구항 1 → HIGH
    - [E-05] HIGH: 문언 회피; 알려진 상호교환 가능성 — 균등의 강한 증거
    - [E-02] HIGH: 문언 충족이 남음 — 이 변경으로는 이 한정을 벗어나지 못함
- **한국: HIGH**
  - 청구항 1 → HIGH
    - [E-05] HIGH: 문언 회피; 과제해결원리 동일·작용효과 동일·치환 용이 가능성
    - [E-02] HIGH: 문언 충족이 남음 — 이 변경으로는 이 한정을 벗어나지 못함
- W12 E-05: 31편에서 '재검토' 표시된 한정 — 해석·사실 확정 전에는 회피 근거로 쓰기 이릅니다.

위험 등급은 입력된 판단 재료를 공개 규칙으로 집계한 것이며 법적 결론이 아닙니다. 채택안은 설계 동결 전에 변리사·변호사의 비침해 의견으로 확인하세요.
(종료코드 0)
```
```
$ python tools/result_check.py <사건 작업장> tasks/T-ESS-001.json
# 결과물 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | 형식 | result.schema.json 통과 |
| 통과 | 필수 산출물 | 모두 있음 |
| 통과 | 산출물 해시 | essence.md |
| 통과 | 산출물 해시 | design_input.json |
| 통과 | 산출물 해시 | da_report.md |
| 미검증 | 자체 검사 | 미검증(통과로 보지 않음): 작동 방식 차이 근거 |
| 통과 | 32편 평가 | 다시 계산: O-TARGET 미국 HIGH·한국 HIGH (법적 결론 아님) |
| 통과 | 다음 처리 | 상위 검수 대기 — 자동 채택하지 않음 |

합계: 실패 0 · 주의 0 · 미검증 1 · 통과 7 → 전체 미검증
(종료코드 0)
```
→ 32편 평가를 다시 계산해 워커가 적은 결론과 맞는지 봅니다.

## E-6 결정 뒤 구성요소가 바뀌면

```
$ python tools/deep_analysis.py status <사건 작업장>
# 정밀 분석 결정과 진행

| 결과 | 항목 | 설명 |
|---|---|---|
| 통과 | DEC-001 | 청구범위 정밀 해석 · T-CONS-001 결과를 case/construction.json에 반영함 |
| 주의 | DEC-001 | 결정 뒤 입력이 바뀜: case/elements.csv — 정밀 분석 결과를 다시 볼지 판단 |
| 통과 | DEC-002 | 발명의 본질 심층 분석 · 필요 없음(HUMAN-01) · 범위 사건 전체 |
| 주의 | DEC-003 | 발명의 본질 심층 분석 · T-ESS-001 결과 검수 대기 — 사람이 확인 뒤 apply_draft로 case/essence.md에 반영 |
| 주의 | DEC-003 | 결정 뒤 입력이 바뀜: case/elements.csv — 정밀 분석 결과를 다시 볼지 판단 |

합계: 실패 0 · 주의 3 · 미검증 0 · 통과 2 → 전체 주의
(종료코드 0)
```
→ 질문 당시와 입력이 다르면 다시 물을지 사람이 판단합니다(자동으로 다시 돌리지 않음).
