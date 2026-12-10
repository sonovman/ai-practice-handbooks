# 실행 어댑터

업무 계층은 개념만 부릅니다: probe_capabilities · create_run · register_task · dispatch_task · receive_events · send_followup · collect_result · mirror_gate · cancel_task · resume_task.

## Orca
0. 사건 작업장을 Orca에 **폴더로** 등록하고(Git 없음: `orca repo add --path <작업장> --kind folder`), 저장소 옆 `+`(새 작업 트리)를 누르지 않습니다. orca 명령은 Orca 안의 터미널에서 칩니다.
1. 설치본 안내를 파일로 받기: `orca skills get orchestration --full > work/orca-help.txt`
2. 기능 확인: `python tools/run_adapter.py probe work/orca-help.txt --out work/orca-caps.json`
   - task-then-worker: `task-create --spec` 뒤 `worker-start --task` (2026. 12. 10. orca.dev 공식 문서 형식)
   - spec-file: `worker-start --spec-file` (예전 키트 문서 형식 — 공식 문서에 없어 설치본으로 재확인)
   - unknown: 명령을 추측하지 않고 수동 모드
3. 명령안: `python tools/run_adapter.py plan <작업장> tasks/<작업>.json --caps work/orca-caps.json` — 실행하지 않습니다. 사람이 확인 후 실행.
4. 오케스트레이션은 Orca의 실험 기능입니다. 명령 옵션은 앱 버전에 따라 바뀝니다.
5. 관문 결과는 approvals/와 대조: `approval_check.py status --orca-gates`.

## 수동
| 모드 | 방식 | 기록 |
|---|---|---|
| two-cli | CLI 세션 두 개를 사람이 연결 | 자동 상태 수신 없음 |
| desktop-cards | 데스크톱 앱 독립 대화 + 인계 카드 | 자동 상태 수신 없음 |
| single-agent-sequential | 한 에이전트 순차 작업 + 별도 사람 검토 | 독립 검토 아님 |
수동 진행을 자동 워커 실행으로 적지 않습니다.

## 중복 방지와 복구
- 키 = 사건 + 작업 + 입력 스냅샷 해시 + 모듈 버전. 같은 키의 실행이 진행 중이면 시작하지 않음.
- 응답이 끊기면 connection_lost → unknown. 사람이 확인해 reconciled를 기록하기 전에는 재시도하지 않음.
- 완료 이벤트는 event_id로 한 번만 반영.
- 워커 완료 → 결과 보고서 검사 → 산출물 검사 → 내용 검토 → 사람 승인 → 다음 작업.
