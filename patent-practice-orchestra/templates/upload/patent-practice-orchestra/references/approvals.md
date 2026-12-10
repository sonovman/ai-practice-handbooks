# 의미 기반 승인

| 승인 ID | 결정 | 승인 주체·시점 |
|---|---|---|
| BASIS_APPROVAL | 기준 청구항·구성요소·핵심 해석 | 사건 담당 변리사, 기술 이해 뒤·전문 모듈 호출 전 |
| QUESTION_RELEASE | 엔지니어 질문지와 수신 범위 | 사건 담당, 발송 전 |
| PUBLIC_SCOPE_RELEASE | 외부 검색어·첨부·조사 범위(승인된 바이트) | 사건 담당(필요 시 보안 담당), 반출 전 |
| POSITION_APPROVAL | 주위적·예비적·보류·폐기 주장 | 사건 책임자, 요지서·서면 작성 전 |
| COUNSEL_BRIEF_RELEASE | 대리인 전달 요지서 | 사건 책임자, 전달 전 |
| TRIBUNAL_PACKAGE_RELEASE | 심판서면·증거인부서·기일 문답 전달본 | 사건 책임자, 대리인 전달 전 |
| REVIEW_REPLY_RELEASE | 대리인 서면 검수 의견 회신 | 사건 책임자, 회신 전 |
| ANALYSIS_REPORT_RELEASE | 조사·대응표 보고서 확정 | 사건 담당, 상위 쟁점 반영 전 |

- 기존 관문 번호(G1~G4)는 프레임워크마다 뜻이 다릅니다. 번호로 합치지 않고 `config/legacy-gates.csv`(references/legacy-gates.csv)로 의미를 대응합니다.
- 승인 기록: approval_id · approval_type · decision(approved/approved_with_conditions/rework/hold/rejected) · actor_id · recorded_at · artifact_refs[path, sha256] · input_snapshot_ref · conditions · unresolved_items · supersedes · entry_method.
- 기준 기록은 사건 작업장의 `approvals/`입니다. Orca 화면의 관문은 표시·연결 수단이며, 둘이 다르면 후속 작업을 보류하고 동기화 문제를 보고합니다.
- 승인 뒤 바이트가 바뀌면(해시 불일치) 그 승인으로 새 파일을 전달할 수 없습니다. 서식만 바뀌어도 변경 확인을 거치고, 실질 변경은 전문 검토와 새 승인.
- 해시는 내용 변경 탐지용입니다. 승인자 신원을 증명하지 않습니다. 파일 이름이나 체크 표시만으로 결정자를 보증하지 않습니다.
- 자동 검사 통과 · 코디네이터 진행 결정 · 사람의 주장 채택 승인은 서로를 대신하지 않습니다.
