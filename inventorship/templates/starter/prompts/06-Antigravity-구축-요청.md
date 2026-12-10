# 06 Antigravity(또는 Claude Code·Codex)에서 작업장 만들기 요청

빈 폴더를 열고 에이전트 창에 붙여 넣습니다. 키트 ZIP을 풀어 둔 폴더라면 3번부터 시킵니다.

```
이 폴더를 '발명자 판별 작업장'으로 만들어 주세요. 개발 지식이 없는 사람도 쓰게 단계마다 무엇을 했는지 한국어로 알려 주세요.
1. 폴더: inbox/(발명신고서 원본, 고치지 않음), work/(질문지·장부·결과), notes/, tools/, prompts/
2. AGENTS.md에 항상 적용 규칙을 쓰세요: 한국어, 결론은 잠정, 한 번에 한 질문, 직급·기여율로 판단 금지, AI는 발명자 아님,
   판례는 references에 있는 것만, 기밀 자료는 외부로 보내지 않음.
3. tools/disclosure_interview.py: inbox의 신고서(Markdown)에서 과제·해결 수단·디자인 요소·참여자를 읽어
   인터뷰 질문지(work/01-질문지.md)와 빈 기여 장부(work/ledger.csv)를 만듭니다. 표준 라이브러리만 쓰세요.
4. tools/inventorship_ledger.py: 장부를 읽어 권리별(특허·디자인) 후보/검토/불인정과 경고(착상자 없는 핵심 요소, 증거 없음,
   외부 후보의 계약, 협업 없음, AI 기재)를 Markdown으로 냅니다.
5. tools/test_tools.py로 두 도구를 시험하고 통과 결과를 보여 주세요.
6. .agents/skills/inventorship-interview/SKILL.md에 인터뷰 순서(본질 → 요소별 착상자 → 걸러내기 → 잠정 결론)를 쓰세요.
7. 끝나면 사용법을 세 줄로 요약해 주세요.
```
