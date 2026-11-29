# 워커 지시문 (수동 모드에서 각 워크트리 채팅창에 붙여 넣기)

## T1 청구항 분해 — 워크트리 `claims`
AGENTS.md 규칙을 따른다. inbox/claims.txt의 청구항 1을 구성요소 A, B, C…로 나눠 work/claims/elements.md에 표로 써라.
열: 기호 | 청구항 문언 그대로 | 쉬운 말 풀이 | 해석이 갈릴 용어 | 명세서 근거 문단. 끝나면 커밋하고 결론 3줄과 미확인 사항을 보고하라.

## T2 선행조사 — 워크트리 `prior-art`
AGENTS.md 규칙을 따른다. inbox/memo.txt의 기준일 이전 공개 문헌 후보를 찾아 work/prior-art/candidates.md에 써라.
열: 문헌번호 | 공개일 | 제목 | 관련 구성요소 | 해당 문단 | 검색식. 실제로 확인한 문헌만. 사용한 검색식 전부를 끝에 남겨라.

## T3 클레임 차트 — 워크트리 `chart`
claims 브랜치의 work/claims/elements.md와 prior-art 브랜치의 work/prior-art/candidates.md를 읽기만 하고
(git show claims:work/claims/elements.md 등), work/chart/chart.md에 구성요소 × 문헌 대응표를 만들어라. 근거 문단이 없으면 "미개시".

## T4 교차검토 — 워크트리 `review`
chart 브랜치의 work/chart/chart.md를 반대편 대리인 입장에서 검토해 work/review/review.md에 써라:
과장된 대응, 놓친 구성요소, 해석 쟁점, 더 찾아볼 문헌. 결론을 단정하지 말 것.
