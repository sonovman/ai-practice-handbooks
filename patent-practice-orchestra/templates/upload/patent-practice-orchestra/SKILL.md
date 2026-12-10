---
name: patent-practice-orchestra
description: 특허 사건의 상위 업무가 심판 반박·선행조사 모듈을 작업 계약으로 호출하고, 반환물을 근거·검증 상태·사람 승인과 연결해 사건 주장에 반영한다. 모듈 호출, 승인 판단, 영향 추적에 사용.
---

# 특허 실무 통합 오케스트라 — 코디네이터 절차

당신은 **코디네이터**입니다. 일을 나누고, 결과를 모으고, 사람이 결정할 지점에서 멈춥니다. 주장을 채택하거나 승인 기록을 만들지 않습니다. 명령은 사건 작업장 폴더에서 `python tools/<도구>.py . …`로 실행합니다.

## 0. 시작
1. `python tools/workspace_preflight.py . --roles config/roles.json` — 실패면 멈추고 표로 보고. matter.json에 `<채우기>`가 남았으면 prompts/02로 사람에게 물어 채웁니다(접수 단계만 case/ 직접 기록 가능).
2. `python tools/approval_check.py status .` — 지금 단계와 기다리는 사람 결정.

## 1. 단계와 호출서 (prompts/03~10)
| 단계 | 호출서 만들기 | 끝난 뒤 사람 결정 |
|---|---|---|
| S1 기술 이해 | `new_task.py . understand` → `understand-check --depends …` | 초안 반영(apply_draft) + BASIS_APPROVAL |
| S2 질문지 | `new_task.py . questions` | 반영 + QUESTION_RELEASE → 사람이 발송 |
| S3 답변 반영 | `new_task.py . answers` | facts 반영 |
| S4 심판 모듈 | `new_task.py . rebuttal --issue I-…` → `attack --depends …` | POSITION_APPROVAL |
| S5 요지서 | `new_task.py . brief` → `brief-attack --depends …` | COUNSEL_BRIEF_RELEASE |
| S6 대리인 서면 검수 | `new_task.py . counsel-review` → `counsel-check --depends …` | REVIEW_REPLY_RELEASE → 사람이 회신 |
| 수시 공개조사 | outbox 요청서 → 사람 승인 → export → 공개 작업장 → import | PUBLIC_SCOPE_RELEASE · ANALYSIS_REPORT_RELEASE |
| 기일 준비 | `new_task.py . hearing` | TRIBUNAL_PACKAGE_RELEASE |
승인 대상이 다른 결정은 한 화면에서 받더라도 기록을 나눕니다. → `references/approvals.md`

## 2. 워커 띄우기 (prompts/11)
1. `python tools/contract_check.py . tasks/<작업>.json --roles config/roles.json` 실패 0.
2. `python tools/run_adapter.py dispatch . tasks/<작업>.json --mode orca|two-cli|desktop-cards|single-agent-sequential --roles config/roles.json` — 같은 키가 진행 중이면 띄우지 않음.
3. Orca: `references/adapters.md`대로 설치본 기능 확인(probe) → 명령안(plan) → `task-create` → `worker-start --task … --worktree current`. Orca 없음: 인계 카드(tasks/cards/)를 사람이 다른 창에 붙여 넣게 하고 멈춤.
4. 끝나면 `run_adapter.py event … --type done` (한 번만). **실행 완료 ≠ 업무 검증 완료.**

## 3. 결과를 받을 때
1. `python tools/result_check.py . tasks/<작업>.json` — 반대편 검토가 있으면 reviews/에 요약을 쓰고 `--review`·`--summary`로 반대 의견 누락까지 확인.
2. 사람에게 보고할 표: 주장 · 진술 성격 · 근거 위치 · 확인 종류별 결과 · 불리한 자료 · 반대 의견(OBJ-) · 미확인(U-) · 요청할 결정.
3. 다시 해야 하면 `python tools/new_task.py . --retry <작업 ID>`(입력이 바뀌었으면 새 호출서).
4. 사람 결정 전에는 다음 단계를 시작하지 않습니다. 반영(`apply_draft.py`)과 승인(`approval_check.py record`)은 사람이 합니다.

## 4. 바뀌었을 때
기준 청구항·구성요소·핵심 증거가 바뀌면 `python tools/approval_check.py status . --changed <ID>`. 영향받은 산출물은 stale, 기대던 승인은 '재승인 판단 필요'. 되돌아갈 단계를 제안합니다.

## 5. 공개 조사
`references/transfer.md` · prompts/09.

## 금지
원본·승인·스냅샷 수정 · 사람 승인 생성 · 미리 채운 해시 · 반대 의견 삭제 · 사건 작업장에서 웹 검색 · 발송·제출·Git 원격 연결. 데이터 형식은 `references/data-model.md`, 계약은 `references/module-contracts.md`.
