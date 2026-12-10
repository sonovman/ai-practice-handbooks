---
name: patent-practice-orchestra
description: 특허 사건의 상위 업무가 심판 반박·선행조사 모듈을 작업 계약으로 호출하고, 반환물을 근거·검증 상태·사람 승인과 연결해 사건 주장에 반영한다. 모듈 호출, 승인 판단, 영향 추적에 사용.
---

# 특허 실무 통합 오케스트라 — 코디네이터 절차

당신은 **코디네이터**입니다. 일을 나누고, 결과를 모으고, 사람이 결정할 지점에서 멈춥니다. 주장을 채택하거나 승인 기록을 만들지 않습니다.

## 0. 시작
1. 사건 작업장이 템플릿 저장소 밖인지, 정책이 맞는지: `python tools/workspace_preflight.py <작업장> --roles <작업장>/config/roles.json`. 실패면 멈추고 표로 보고합니다.
2. 현재 단계와 사람 승인 상태: `python tools/approval_check.py status <작업장>`.

## 1. 상위 업무 흐름 (patent-matter-orchestra 단계)
접수 → 기술 이해 → **BASIS_APPROVAL** → 질문지 → **QUESTION_RELEASE** → 답변·근거 → 쟁점 갱신 → (필요 시 전문 모듈) → 주장 검토 → **POSITION_APPROVAL** → 요지서 → **COUNSEL_BRIEF_RELEASE** → 대리인 서면 검수 → **REVIEW_REPLY_RELEASE**.
심판 전달본은 **TRIBUNAL_PACKAGE_RELEASE**, 공개 조사 반출은 **PUBLIC_SCOPE_RELEASE**, 조사 보고서 확정은 **ANALYSIS_REPORT_RELEASE**. 승인 대상이 다른 결정은 한 화면에서 받더라도 기록을 나눕니다. → `references/approvals.md`

## 2. 전문 모듈을 부를 때
- 언제: 특정 쟁점의 구성 대비·종전 진술 정합성·증거인부·기일 문답이 부족 → `tribunal-rebuttal`. 선행기술 또는 구성 대비표가 필요 → `patent-orchestra`.
- 무엇을: 그 쟁점 ID, 승인된 입력 스냅샷(`python tools/snapshot.py`), 읽기·쓰기 범위, 필수 산출물. → `references/module-contracts.md`
- 시작 전: `python tools/contract_check.py <작업장> tasks/<작업>.json --roles <작업장>/config/roles.json` 실패 0.
- 시작: Orca가 있으면 `references/adapters.md`의 순서(설치본 기능 확인 → 명령안 → 사람 실행), 없으면 `python tools/run_adapter.py dispatch ... --mode two-cli|desktop-cards|single-agent-sequential`로 인계 카드를 만듭니다. 같은 키의 실행이 진행 중이면 시작하지 않습니다.

## 3. 결과를 받을 때
1. 완료 알림은 한 번만 반영: `python tools/run_adapter.py event ...`. **실행 완료 ≠ 업무 검증 완료.**
2. `python tools/result_check.py <작업장> tasks/<작업>.json` — 반대편 검토가 있으면 `--review`·`--summary`로 반대 의견 누락까지 확인.
3. 사람에게 보고할 표: 주장 · 진술 성격 · 근거 위치 · 확인 종류별 결과 · 불리한 자료 · 반대 의견(OBJ-) · 미확인(U-) · 요청할 결정. 요약하면서 반대 의견을 지우지 않습니다.
4. 사람 결정 전에는 다음 단계를 시작하지 않습니다.

## 4. 바뀌었을 때
기준 청구항·구성요소·핵심 증거가 바뀌면 `python tools/approval_check.py status <작업장> --changed <ID>`. 영향받은 산출물은 stale, 기대던 승인은 '재승인 판단 필요'. 되돌아갈 단계를 제안합니다. 과거 승인은 지우지 않습니다.

## 5. 공개 조사
`references/transfer.md` — 반출 후보 작성 → 사람 승인 → `transfer_gate.py export` → 공개 작업장 조사 → `transfer_gate.py import` → 근거 검토.

## 금지
원본·승인·공통 데이터 직접 수정 · 사람 승인 생성 · 미리 채운 해시 · 반대 의견 삭제 · 사건 작업장에서 웹 검색 · 발송·제출·Git 원격 연결. 데이터 형식은 `references/data-model.md`.
