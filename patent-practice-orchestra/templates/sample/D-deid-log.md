# 비식별화 점검 — 배포 전 관문

> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, '사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).


## 키트(starter) 전체

```
$ python tools/deid_scan.py <starter>
# 비식별화 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 주의 | config/orca-help-samples/documented-2026-12-10.txt | 파일·폴더 이름: 실제 날짜 모양 |
| 주의 | config/orca-help-samples/documented-2026-12-10.txt | 1줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 5줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 12줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 114줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 131줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 148줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 165줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 180줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 182줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 197줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 199줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 214줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 216줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 237줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 255줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 261줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.json | 279줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 5줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 9줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 10줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 11줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 12줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 13줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 14줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 15줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 16줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 17줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_construed.md | 18줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 5줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 9줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 24줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 25줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 26줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 27줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 28줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 29줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 30줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 31줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 32줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/chart_from_30.json | 33줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_bad.json | 8줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_bad.json | 10줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_bad.json | 152줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_bad.json | 167줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_good.json | 3줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_good.json | 40줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/sample/construction_good.json | 42줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/tools/test_construe_check.py | 43줄: 실제 날짜 모양 |
| 주의 | kits/claim-construction/tools/test_construe_check.py | 46줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 5줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 12줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 114줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 131줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 148줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 165줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 180줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 182줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 197줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 199줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 214줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 216줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 237줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 255줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 261줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/chart_construed_31.json | 279줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/design_input.json | 27줄: 실제 날짜 모양 |
| 주의 | kits/design-around/sample/design_input.json | 43줄: 실제 날짜 모양 |
| 주의 | tools/run_adapter.py | 91줄: 실제 날짜 모양 |
| 주의 | tools/run_demo.py | 314줄: 실제 날짜 모양 |

합계: 실패 0 · 주의 70 · 미검증 0 · 통과 0 → 전체 주의
(종료코드 0)
```
→ '실제 날짜 모양' 주의는 문서 작성일 등 의도한 날짜인지 사람이 확인합니다.

## 일부러 심은 식별정보 후보 — 값은 다시 적지 않음

```
$ python tools/deid_scan.py <임시>/leak-test
# 비식별화 점검

| 결과 | 항목 | 설명 |
|---|---|---|
| 실패 | note.md | 1줄: 심판 사건번호 모양 |
| 실패 | note.md | 2줄: 사용자 절대경로 |
| 실패 | note.md | 3줄: 이메일 |

합계: 실패 3 · 주의 0 · 미검증 0 · 통과 0 → 전체 실패
(종료코드 1)
```
