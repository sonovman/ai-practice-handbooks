---
trigger: model_decision
description: 특허 사건의 심판 반박·선행조사·대응표를 전문 모듈로 맡기거나, 모듈 결과를 사건 주장에 반영하거나, 승인·재실행을 판단할 때 적용
---

# 모듈 호출·반환 규칙

- 호출 전: 호출 목적과 쟁점(I-)을 한 문장으로. 필요한 선행 승인(BASIS_APPROVAL 등)이 유효한지 `python tools/contract_check.py <작업장> tasks/<작업>.json --roles config/roles.json`으로 확인. 실패면 시작하지 않습니다.
- 모듈에는 승인된 입력 스냅샷과 해당 쟁점만 넘깁니다. 사건 전체 폴더를 넘기지 않습니다.
- 반환 상태: ready_for_review · partial · needs_input · needs_decision · failed · cancelled. 어떤 상태도 자동 채택이 아닙니다.
- 반환 뒤: `python tools/result_check.py`로 점검 → 사람이 출처·검증 상태를 보고 POSITION_APPROVAL 등으로 결정 → 그때 승인된 주장 집합에 반영.
- 기준 청구항·핵심 증거가 바뀌면 `python tools/approval_check.py status <작업장> --changed <ID>`로 영향받는 산출물·승인을 표시하고, 해당 단계로 되돌아갑니다.
- 조사 워커는 청구항 해석이나 구성요소 번호를 바꾸지 않습니다. 바꿔야 하면 변경안만 제안합니다.
