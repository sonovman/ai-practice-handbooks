# 03 반복 일을 스킬로

방금 한 일의 절차를 .claude/skills/<영문 소문자-하이픈 이름>/SKILL.md 스킬로 만들어 줘.
- 머리말: name(폴더 이름과 같게), description("무엇을 + …할 때 사용", 200자 안쪽)
- allowed-tools는 꼭 필요할 때만, Claude Code 도구 이름(Read, Edit, Write, Bash(명령 *))으로. 이건 '제한'이 아니라 '미리 허락'이다.
- 본문: 번호 매긴 절차, 하지 말 것 1~3개, 출력 양식은 assets/로.
다 만들면 `python tools/cc_doctor.py` 결과를 보여 줘.
