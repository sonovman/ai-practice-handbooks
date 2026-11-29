---
name: agent-harness
description: 에이전트 작업에 빈칸 체크포인트·단계별 가이드·교차 검수·피드백 원장을 붙이거나, 새 스킬 패키지를 만들고 점검할 때 사용한다. 규칙을 늘리는 대신 빈칸과 기계 대조로 통제한다.
---

# 에이전트 하네스·스킬 패키지 관리

목표: 규칙 문장을 늘리지 않고, ① 단계 옆의 짧은 가이드 ② 결과 직전의 빈칸 ③ 기계 대조 ④ 다른 눈의 검수 ⑤ 사람 승인으로 품질을 지킨다.
도구는 `scripts/agentkit.py`(키트에서는 `tools/agentkit.py`)이며 Python 3 표준 라이브러리만 쓴다.

## A. 새 스킬 패키지 만들기
1. 반복되는 일 하나를 고른다. 사용자에게 입력·출력·완료 기준을 한 줄씩 묻는다.
2. assets/skill-template.md를 복사해 `<스킬이름>/SKILL.md`를 만든다. 이름은 영문 소문자·하이픈, 폴더 이름과 같게.
3. description 한 문장에 "무엇을 + 언제(…할 때 사용)"를 넣는다. 200자 안쪽(claude.ai 업로드 기준). triggers 같은 별도 필드는 만들지 않는다.
4. 본문은 번호 매긴 절차로 쓰고 500줄 안쪽. 출력 양식은 assets/ 또는 templates/, 긴 배경지식은 references/로 뺀다.
5. `python scripts/agentkit.py lint <스킬 폴더>` 실행 → [실패] 0이 될 때까지 고친다.

## B. 기존 작업에 하네스 붙이기
1. 작업을 단계로 나누고 단계마다 1~2쪽 가이드를 둔다. 예시는 references/checkpoint-forms.md의 특허 8단계.
2. 결과물 직전 단계에 빈칸 체크포인트를 둔다. 양식은 references/checkpoint-forms.md — 일의 무게에 따라 light(10줄)와 full.
3. 빈칸에는 파일·단락(또는 줄)·원문 인용을 적게 한다. 체크(V) 칸은 쓰지 않는다.
4. 채운 양식을 `python scripts/agentkit.py checkpoint <양식> --root <작업 폴더>`로 대조한다. 지어낸 단락 번호, 다른 단락의 인용, 빈칸 그대로가 [실패]로 나온다.
5. 같은 체크포인트가 3번 연속 실패하면 멈추고 사람에게 넘긴다.

## C. 교차 검수
1. 작성한 대화에서 "잘 됐니?"로 끝내지 않는다.
2. 새 세션 또는 다른 회사 모델에 결과물 + 원본 + 체크포인트를 주고 검수 프롬프트(키트 prompts/03-cross-review.md)를 쓴다.
3. 검수 의견은 사람이 채택 여부를 정한다. 문서를 고치는 모델은 하나(메인)로 정한다.

## D. 피드백을 자산으로 (딥트윈 라이트)
1. 전문가 피드백은 "왜"가 담긴 문장으로 받는다.
2. `agentkit.py ledger add --twin memory/twin-<도메인> --tag <판단 유형> --feedback "..."`로 판단 기록에 남긴다.
3. `ledger promote`가 같은 태그 3건 이상을 원칙 후보로 보여 준다. 사람이 문장을 다듬어 `ledger approve` 한 것만 principles.md에 들어간다.
4. 도메인마다 폴더를 나눈다(진보성, 명세서 초안, 대비표 등). 자세한 구조는 references/memory-and-twin.md.

## E. 기록과 헬스 체크
1. 단계마다 `agentkit.py log work/run-log.jsonl --step NN --tokens N --seconds S [--checkpoint CP-n --passed yes|no]`.
2. `agentkit.py health work/run-log.jsonl --max-tokens 150000 --max-seconds 90` — 한도는 일에 맞게 정한다.

## 하지 말 것
- 실수할 때마다 AGENTS.md에 규칙을 덧붙이기(대신 빈칸 하나를 추가).
- 시작 전에 모든 참고 문서를 읽히기.
- 한 세션의 즉흥 지시를 공통 규칙으로 옮기기.
- 기밀 자료를 외부 관찰 서비스·공개 저장소로 보내기.

참고: references/skill-package-standard.md(표준 필드·폴더 규칙), references/checkpoint-forms.md, references/memory-and-twin.md
