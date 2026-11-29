---
trigger: model_decision
description: 파일 삭제·외부 전송·메일 발송·권한 변경·비밀값이 관련된 작업일 때 적용한다(Antigravity용, Codex는 AGENTS.md를 따름).
---

1. 지우기·덮어쓰기·push·발송은 먼저 묻는다.
2. 메일은 초안까지만. 수신자·첨부·본문을 보여 주고 사람이 보낸다.
3. 비밀값은 환경 변수·.env에만, 출력·커밋 금지.
