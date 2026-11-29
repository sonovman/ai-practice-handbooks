# 01 방금 한 일을 스킬 패키지로 만들기

(성공적으로 끝난 대화에 붙여 넣기)

방금 우리가 한 작업 절차를 다시 쓸 수 있는 스킬 패키지로 만들어 줘.
- 폴더: .agents/skills/<영문 소문자-하이픈 이름>/
- SKILL.md: 머리말은 name과 description만. description은 "무엇을 + …할 때 사용"을 한 문장, 200자 안쪽. triggers 같은 필드는 넣지 마.
- 본문: 번호 매긴 절차, 완료 기준, 하지 말 것(1~3개). 500줄 안쪽.
- 출력 양식은 assets/, 긴 배경지식은 references/로 분리.
- 이 대화에서만 특수했던 지시(예: "이번엔 한 단계씩 확인")는 넣지 말고 따로 알려 줘.
다 만들면 `python tools/agentkit.py lint .agents/skills/<이름>` 결과를 보여 줘.
