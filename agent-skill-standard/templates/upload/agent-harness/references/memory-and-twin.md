# 세 가지 기억과 딥트윈 라이트

## 세 가지 기억 — 처음엔 파일로
| 기억 | 묻는 것 | 처음 시작 | 커지면 |
|---|---|---|---|
| 절차(어떻게) | 일하는 순서 | 스킬·pipeline/guides (Git 관리) | 그대로 |
| 의미(무엇이 사실) | 법조문·심사기준·공보 | knowledge/ 폴더 + 파일명 규칙 | 검색(RAG)·사내 검색 |
| 일화(지난번 무엇을) | 지난 작업·교정 이력 | work/notes.md, 피드백 원장 | 요약 색인 + 관련 몇 건만 꺼내기 |

## 딥트윈 3층
1. 기억 — 사실 자료(공보, 선행문헌, 작업 로그)
2. 판단 — 전문가가 실제로 내린 판단과 이유 (judgments.jsonl)
3. 원칙 — 반복된 판단에서 사람이 승인한 문장 (principles.md)

## 운영
- 도메인마다 폴더: memory/twin-obviousness, memory/twin-spec-draft …
- 피드백은 "무엇이 틀렸고, 나라면 무엇을 근거로 어떻게 판단했는지" 문장으로.
- promote는 후보만 보여 준다. approve는 사람이 한다. 원칙이 틀리면 principles.md에서 지우고 이유를 work/notes.md에.
- 작업을 시작할 때 principles.md(짧음)는 읽고, judgments.jsonl은 같은 태그의 최근 몇 건만 본다.
