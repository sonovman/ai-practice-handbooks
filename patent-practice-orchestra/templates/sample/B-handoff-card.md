[인계 카드 — 합성 예시]

사건: DEMO-MATTER-001
작업: DEMO-TASK-TR-001 / attempt-001
모듈: tribunal-rebuttal (scope-confirmation)
쟁점: I-002
입력 기준: DEMO-SNAPSHOT-001
역할: argument_author · 프로필 WRITER_A
실행 방식: 두 CLI 세션을 사람이 연결 — 자동 상태 수신 없음 — 사람이 완료를 알림

읽을 것: snapshots/DEMO-SNAPSHOT-001, case/elements.csv, case/issues.csv, case/facts.csv, record/originals/DEMO-EV-002.txt, record/originals/DEMO-EV-003.txt
쓸 곳(여기만): work/DEMO-TASK-TR-001/attempt-001
필수 산출물: argument.md, evidence-links.csv, risks.md, result.json
외부 검색: 금지

지킬 것: 원본·공통 데이터·승인 파일을 고치지 않는다. 수정 제안은 proposals.json으로.
주장마다 근거·불리한 자료·미확인 사항을 함께. 해시·검사 결과는 실제로 계산한 값만.

다 되면: result.json(status 포함)을 쓰고, 사람(코디네이터)에게 완료를 알린다.
돌아갈 곳: matter.position_review
중복 방지 키: 4380d2f5c85f6eeb
