---
trigger: model_decision
description: 결과물(보고서·대비표·초안)을 내기 직전, 근거 인용이 필요한 분석, 스킬을 새로 만들거나 고칠 때 적용한다.
---

# 빈칸 체크포인트 규칙

1. 결과물 직전에 pipeline/checkpoints/의 해당 양식(가벼운 일은 light, 납품·소송용은 full)을 work/에 복사해 빈칸을 채운다.
2. 빈칸에는 파일 경로, 단락 번호([0042]) 또는 줄 번호, 원문 그대로의 인용을 적는다. 기억으로 쓰지 말고 파일을 다시 열어 확인한다.
3. `python tools/agentkit.py checkpoint work/<양식>.md --root .` 결과의 [실패]를 모두 고친다.
4. 스킬을 만들거나 고친 뒤에는 `python tools/agentkit.py lint <스킬 폴더>`로 머리말·참조 파일·폴더 구조를 점검한다.
5. 작업 기록은 `agentkit.py log work/run-log.jsonl --step NN --tokens N --checkpoint CP-n --passed yes|no`로 남긴다.
