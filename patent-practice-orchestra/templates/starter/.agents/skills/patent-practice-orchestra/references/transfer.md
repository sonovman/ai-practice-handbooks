# 사건 작업장 ↔ 공개 조사 작업장

```
반출 후보 작성(public-transfer/outbox/) → 사람 검토(조합 노출 포함) → PUBLIC_SCOPE_RELEASE
→ transfer_gate.py export(승인된 바이트만, 무작위 PUB- ID) → 공개 작업장 조사
→ 결과 CSV(doc_no·url·pub_date·locator·checked_at·check_level) → transfer_gate.py import
→ derived/public-import/<PUB-ID>.csv(신뢰하지 않는 외부 자료) → 근거 대조 → 상위 쟁점 반영
```
- 공개 작업장에는 사건 ID·당사자 이름이 없습니다. PUB- ID와 사건의 대응표는 사건 작업장 public-transfer/jobs.csv에만.
- check_level: original_verified(원문 확인) · search_summary(검색 결과 요약만) · not_accessible(원문 접근 못 함 — '미개시' 아님).
- 문헌의 원문 확인과 이 사건에 대한 적용 타당성은 따로 판단합니다.
- 내부 분석 서비스 사용도 정책입니다. '웹 검색을 하지 않는다'는 규칙만으로 내부 자료가 모델 서비스로 가지 않는다고 말할 수 없습니다. 허용 서비스는 matter.json policy_profile.
