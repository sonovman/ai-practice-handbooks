# 전문 작업 맡기기와 결과 회신

모든 작업지시서(tasks/<task_id>.json)의 공통 항목: `task_id · attempt_id · matter_id · module · profile · purpose · issue_ids · input_snapshot · requires_approvals · assignment(role, agent_profile, execution_mode) · depends_on · read_scope · write_scope · required_outputs · network_policy · external_search · return_to · module_version`. 형식은 `schemas/task.schema.json`.

| 항목 | 상위 업무 patent-matter-orchestra | 심판 전문 tribunal-rebuttal | 조사·대응표 patent-orchestra |
|---|---|---|---|
| 의뢰 목적·조건 | 사건 전체 진행(의뢰받지 않고 의뢰함) | 특정 쟁점의 구성별 반박·종전 진술 정합성·공격 검토·증거인부·기일 문답이 필요할 때 | 선행기술 조사(prior_art) 또는 구성 대비표(scope_comparison)가 필요할 때 |
| 필수 입력 | 사건 유형·당사자 역할·목표·기록 위치·기한 출처 | 승인된 기준 청구항·구성요소(BASIS_APPROVAL), 대상 쟁점, 필요한 기록 목록 | 조사 목적·기준일·승인된 구성요소, prior_art는 승인된 공개 입력 묶음(PUBLIC_SCOPE_RELEASE) |
| 선택 입력 | 기존 서면, 대리인 형식 요구 | 기존 주장 초안, 관련 사건 진술표, 추가 시험 요청 | 기존 검색식, 이미 아는 문헌 |
| 시작 전 조건 | 작업장 시작 점검 통과 | contract_check 실패 0 · 스냅샷 해시 일치 | 같음 + 외부 검색이면 public_only·공개 묶음만 읽기 |
| 읽기 | 사건 작업장 | read_scope에 적힌 스냅샷·원본 | prior_art: 공개 작업장의 input/만 · scope_comparison: 사건 작업장(외부 검색 금지) |
| 쓰기 | 작업지시서·진행 기록·통합안 | work/<task>/<attempt>/ 만 | 같음(공개 조사는 공개 작업장 result/ → 반입) |
| 필수 산출물 | 단계별 이해표·질문지·쟁점표·요지서·검수표 | argument.md · evidence-links.csv · risks.md · (공격) attack.md · (기일) hearing-qa.md · evidence-admission.md · result.json | search-log.csv(검색식·일시·건수) · 후보 문헌표 · 대응표 · cross-check · result.json |
| 완료 기준 | 단계 검사 + 해당 승인 | 근거 위치가 원본 위치로 이어지고 불리한 자료·반대 의견·미확인 사항이 있음 | 문헌별 문헌번호·공개일·문단·확인 수준, 검색 한계 기록 |
| 사람 결정 | 각 승인 | 주위적·예비적·보류 선택(POSITION_APPROVAL), 전달본(TRIBUNAL_PACKAGE_RELEASE) | 반출 범위(PUBLIC_SCOPE_RELEASE), 보고서 확정(ANALYSIS_REPORT_RELEASE) |
| 회신 위치 | — | matter.position_review | matter.evidence_review |
| 재실행 | — | 새 attempt_id + retry_of, 이전 결과는 미채택으로 보존 | 같음. 검색어 확대는 새 반출 승인 |

## 정밀 분석 두 가지 — 상위 업무 안의 선택 단계

| 항목 | 청구범위 정밀 해석 (`construe`) | 발명의 본질 심층 분석 (`essence`) |
|---|---|---|
| 시작 조건 | 사용자에게 묻고 decisions/DEC-…에 yes · case/elements.csv에 구성요소 | 같음(쟁점별 결정 가능) |
| 절차·템플릿 | 31편 claim-construe 스킬, prompts/deep-claim-construction 01~05 | 32편 design-around 스킬, prompts/deep-design-around 01~05(본질 분석으로 읽기) |
| 입력 변환 | derived/<작업>-ledger.json(구성요소 E-0N = 원장 ID) | derived/<작업>-design-skeleton.json(해석 작업을 --depends로 주면 해석 문장 포함) |
| 필수 산출물 | construction.json · construe-check.md · chart_construed.json · impact.md · result.json | essence.md · design_input.json · da_report.md · result.json |
| 회신 점검 | result_check가 construe_check를 다시 돌림, '재검토' 행 표시 | result_check가 design_around_eval을 다시 계산 |
| 반영 | 사람: apply_draft → case/construction.json → BASIS_APPROVAL에 포함 | 사람: apply_draft → case/essence.md → POSITION_APPROVAL에 포함 |

## 결과 보고서(result.json) — `schemas/result.schema.json`
`task_id · attempt_id · input_snapshot · status · artifacts[path, sha256] · checks[check, result] · unresolved_items · requested_decisions · missing_inputs · review_mode`

| status | 뜻 | 상위 처리 |
|---|---|---|
| ready_for_review | 필수 결과와 검사 보고 준비 | 상위 검수. 자동 채택 금지 |
| partial | 일부만 | 완료·제외 범위 확인 |
| needs_input | 원본·설정 부족(missing_inputs 필수) | 보완 요청 후 새 attempt |
| needs_decision | 사람 선택 필요(requested_decisions 필수) | 선택지와 영향 제시 |
| failed | 실행·형식·필수 검사 실패 | 원인 확인 후 재시도 |
| cancelled | 중단 | 미채택으로 보존 |

review_mode: `cross_model`(다른 모델 계열) · `same_model_new_session`(같은 계열의 새 대화) · `human` · `self_check`. 서로 같은 검증 수준으로 적지 않습니다.

## 예: 상위 업무가 'I-002 구성 대비와 종전 진술 검토가 부족'하다고 판단하면
1. `snapshot.py`로 I-002에 필요한 파일만 스냅샷 → 2. tribunal-rebuttal 작업지시서(쟁점 I-002, profile scope-confirmation) → 3. contract_check → 4. 작성 워커 회신(반박안·근거 연결·불리한 자료·미확인) → 5. 다른 계열 반대편 검토(attack.md, 원래 초안 그대로) → 6. result_check(반대 의견 보존 포함) → 7. 사람이 POSITION_APPROVAL → 8. 그때 승인된 주장 집합에 반영.
