# 공통 사건 데이터 (JSON·CSV·Markdown — 별도 DB·서비스 없음)

| 파일 | 핵심 열 |
|---|---|
| case/matter.json | matter_id, procedure, jurisdiction, objective, party_roles[], related_matter_ids[], policy_profile{git_policy, allowed_services, public_services, external_search_default, data_classes} |
| case/deadlines.csv | deadline_id, action, due_at, timezone, source_ref, completion_status, confirmed_by |
| case/claims.csv | claim_id, version, text_ref, basis_status, approval_id |
| case/elements.csv | element_id, claim_version_ref(CLAIM-001@v1), text_span, description_ref, figure_ref |
| case/issues.csv | issue_id, type, question, status, owner, element_ids |
| case/legacy_ids.csv | new_id, legacy_id, legacy_scheme, cited_in, note — 기존 쟁점 번호를 지우지 않고 대응 |
| case/assertions.csv | assertion_id, issue_id, statement, statement_type, proposed_position |
| case/questions.csv | question_id, issue_id, question, recipient_role, requested_evidence, status, version |
| case/answers.csv | answer_id, question_id, respondent, answered_at, answer, confidence(confirmed/estimate/unknown), evidence_ids |
| case/facts.csv | fact_id, subject_id(대상), property, value, unit, conditions(측정 조건), statement_type, source |
| case/evidence.csv | evidence_id, title, original_ref, access_class, version (해시는 스냅샷 manifest에) |
| case/citations.csv | citation_id, document_id, locator(pdf_page_index·printed_page_label·paragraph·figure), quote_ref, verification_ref |
| case/caselaw.csv | caselaw_id, point, status(원문 확인 상태), note |
| case/prior_statements.csv | statement_id, related_matter_id, source_ref, premise, affected_issue_id |
| case/links.csv | from_id, relation, to_id, version_ref — from이 to에 기댄다 |
| case/verifications.json | verification_id, subject_id, check_type, result, checked_by, input_version, source_locator |
| case/artifacts.json | artifact_id, path, inputs[] |
| approvals/*.json | schemas/approval.schema.json |
| snapshots/<ID>/manifest.json | 입력 파일 경로·해시 |

## 세 가지를 따로 적는다
- 진술 성격(statement_type): confirmed_fact · party_assertion · engineer_estimate · analysis_opinion · unverified
- 확인 종류(check_type): exists(문헌 존재) · extract_match(추출문 대조) · original_visual(원본 시각 확인) · context_review(문맥 검토) · expert_application(전문 적용 검토)
- 검사 결과(result): pass · warn · fail · unverified(통과로 보지 않음)
엔지니어가 '확인'이라고 답했다는 사실만으로 confirmed_fact로 올리지 않습니다.

## 원본 위치
PDF 내부 쪽 순서(pdf_page_index)와 문서에 인쇄된 면수(printed_page_label)가 다르면 둘 다 적습니다. 문단·도면 번호도 따로.

## 추적 사슬
결론 → 주장(A-) → 사실·인용(F-·CIT-) → 원본 위치·버전 → 검증 기록(V-) → 산출물(ART-) → 승인(APR-). 입력이 바뀌면 links.csv를 거꾸로 따라 영향받는 산출물과 승인을 표시합니다(approval_check.py --changed).

## 기존 형식에서 옮길 때(필드 수준)
기존 사건 식별 필드 → matter_id · 절차·단계 필드 → procedure · 우리/상대방/대리인 객체 → party_roles · 청구항 설명 문자열 → claims.csv + BASIS_APPROVAL · 쟁점의 구성 열 → links.csv(issue about element) · 원문 위치 문자열 → citations.locator · 답변의 질문 번호 → question_id · 판례 확인 상태 → verifications(check_type별) · 주장 채택 값 → proposed_position + POSITION_APPROVAL · 기한 완료 여부 → completion_status + confirmed_by. 실제 값의 대응은 사건 작업장 안에서만 다룹니다.
