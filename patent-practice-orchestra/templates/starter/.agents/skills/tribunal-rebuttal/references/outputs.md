# 산출물 형식

## argument.md
```
# I-00N 반박안 (profile)
- 주장(A-00N, statement_type): 한 문장
- 근거: 증거 ID · PDF 쪽 · 인쇄 면수 · 문단
- 불리한 자료: …
- 예상 반박: …
- 미확인: U-00N …
```
## evidence-links.csv
`assertion_id,statement_type,source_locator`
## risks.md
종전 진술 충돌 → 불리한 증거 → 해석 위험 순.
## attack.md (반대편 검토 — 원래 초안은 고치지 않음)
`- OBJ-00N 공격 한 줄 — 근거 위치` 와 `- U-00N 미확인 사항`. 코디네이터는 요약할 때 OBJ-·U- 번호를 지우지 않습니다.
## hearing-qa.md · evidence-admission.md
예상 질문 · 답변 요지 · 근거 위치 / 상대방 증거별 인부 의견 초안(인정·부인·부지 후보와 이유) — 모두 '초안', 결정은 사람.
## result.json
```json
{"task_id":"…","attempt_id":"attempt-001","input_snapshot":"…","status":"ready_for_review",
 "artifacts":[{"path":"work/…/argument.md","sha256":"<실제로 계산한 값>"}],
 "checks":[{"check":"근거 위치 형식","result":"pass"},{"check":"원본 시각 확인","result":"unverified"}],
 "unresolved_items":["U-001 …"],"requested_decisions":[],"missing_inputs":[],"review_mode":"cross_model"}
```
