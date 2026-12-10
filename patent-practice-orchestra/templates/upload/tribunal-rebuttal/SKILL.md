---
name: tribunal-rebuttal
description: 특허 심판 쟁점 하나를 받아 원본 대조, 구성요소별 반박, 종전 진술 정합성, 반대편 공격, 증거인부·기일 문답 초안을 근거·미확인 사항과 함께 회신한다. 권리범위확인·무효심판 반박에 사용.
---

# 심판 전문 모듈 — 반박·정합성·공격·기일 준비

상위 업무가 넘긴 **작업지시서(tasks/*.json)의 쟁점과 입력만** 다룹니다. 결과는 `work/<task_id>/<attempt_id>/`에 쓰고 `result.json`으로 회신합니다. 주장을 채택하지 않습니다.

## 0. 받기
- 작업지시서의 module·profile·issue_ids·input_snapshot·read_scope·write_scope·required_outputs를 확인합니다.
- profile에 따라 검토 구조가 다릅니다 → `references/profiles.md`. 이름만 바꿔 같은 틀로 처리하지 않습니다.
- 필요한 원본이 read_scope에 없으면 추측하지 말고 status=needs_input, missing_inputs에 적어 회신합니다.

## 1. 역할별 작업
| 역할(assignment.role) | 할 일 | 산출물 |
|---|---|---|
| argument_author | 쟁점표와 원본 대조 → 구성요소별 반박안 → 종전 진술·관련 사건·기준 청구항 정합성 → 불리한 자료 | argument.md · evidence-links.csv · risks.md |
| opposing_reviewer | 상대방(심판관) 입장에서 공격. 원래 초안은 고치지 않음 | attack.md (OBJ-001…, 미확인 U-001…) |
| evidence_checker | 인용 문장·면수·수치·부호를 원본과 대조 | crosscheck.md |
| argument_author(기일) | 구술심리 진술 요지·예상 문답·증거인부 초안 | hearing-qa.md · evidence-admission.md |

## 2. 쓰는 법
- 주장마다: 진술 성격(statement_type) · 근거(원본 위치: 증거 ID·PDF 쪽·인쇄 면수·문단) · 불리한 자료 · 예상 반박 · 미확인 사항.
- evidence-links.csv 열: assertion_id, statement_type, source_locator. confirmed_fact는 원본 위치가 반드시 있어야 합니다.
- 주위적·예비적·보류 주장은 **후보**로만 표시합니다(선택은 사람이 POSITION_APPROVAL로).
- 종전 진술과 어긋나면 숨기지 말고 risks.md 맨 위에.
- 판례는 원문 확인 상태가 기록된 것만. 합성 ID(DEMO-CASELAW-*)는 법적 근거로 쓰지 않음.

## 3. 회신
result.json: status · artifacts[path, sha256 — 실제 계산값] · checks[check, result: pass/warn/fail/unverified] · unresolved_items · requested_decisions · missing_inputs · review_mode. 형식은 상위 패키지의 `schemas/result.schema.json`. 형식·내용 보기는 `references/outputs.md`.
