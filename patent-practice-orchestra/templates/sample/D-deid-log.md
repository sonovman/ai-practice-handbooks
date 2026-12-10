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
| 주의 | tools/run_adapter.py | 91줄: 실제 날짜 모양 |
| 주의 | tools/run_demo.py | 311줄: 실제 날짜 모양 |

합계: 실패 0 · 주의 4 · 미검증 0 · 통과 0 → 전체 주의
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
