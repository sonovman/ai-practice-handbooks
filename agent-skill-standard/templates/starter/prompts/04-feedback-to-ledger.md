# 04 전문가 피드백을 원장에 남기기

아래 피드백을 판단 기록으로 남겨 줘.
1. 판단 유형 태그를 하나 정한다(예: 현저한효과, 단순설계변경, 결합동기). 기존 태그가 있으면 그걸 쓴다(`python tools/agentkit.py ledger show --twin memory/twin-<도메인>`).
2. 피드백 문장은 고치지 말고 그대로, 사건 요지와 에이전트 초안 요지는 한 줄씩.
3. `python tools/agentkit.py ledger add --twin memory/twin-<도메인> --tag <태그> --case "<요지>" --draft "<초안 요지>" --feedback "<피드백>"`
4. 이어서 `ledger promote --min 3` 결과를 보여 주되, approve는 내가 문장을 정한 뒤에만 한다.

피드백:
(여기에 붙여 넣기)
