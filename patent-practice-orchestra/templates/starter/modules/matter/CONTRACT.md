# 상위 업무 — patent-matter-orchestra (48편 키트를 이 의뢰·회신 기준으로 연결)

- 역할: 사건 접수부터 대리인 서면 검수까지 전체 절차와 사건 상태 관리. 전문 모듈을 맡기고 결과물을 검수해 사람 승인 뒤 반영.
- 48편 키트에서 재사용: 인터뷰·질문지·요지서·검수 절차, claim_split·question_gen·answers_check·brief_lint·logic_check·review_draft.
- 바꾸는 것: 관문 G1~G4 → 의미 기반 승인(config/legacy-gates.csv) · matter_status.py의 '파일 존재' 판정 → approval_check.py의 해시·영향 판정 · matter_preflight.py의 작업장 루트 Git 점검 → workspace_preflight.py의 상위 저장소·활성 제외 규칙·허용 서비스 점검.
- 회신을 받는 위치: matter.position_review(심판 모듈) · matter.evidence_review(조사 모듈).
