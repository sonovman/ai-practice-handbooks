# 시범 자료 — 주제 「LLM의 토큰」

이 폴더는 키트를 실제로 돌려 본 기록입니다(2026. 12. 8. 핸드북 제작 환경 Linux · Python 3.13, 표준 라이브러리만).
학습자 글(01·03)과 교재 발췌(source.txt)는 시범을 위해 지어낸 문장이고, 점검 결과(02·04·06)와 복습 일정(07·08)은 도구가 실제로 출력한 그대로입니다.
05-coaching-log.md는 이 핸드북을 작성한 AI(Claude)가 feynman-coach 스킬 절차대로 코치 역할을 한 대화의 앞부분입니다.

| 파일 | 내용 |
|---|---|
| source.txt | 교재 발췌(가상) |
| 01-first-explanation.md | 첫 백지 설명(교재 문장을 거의 그대로 옮긴 상태) |
| 02-check-first.md | `jargon_check.py 01 --terms ../starter/notes/terms-example.txt --source source.txt` 결과 |
| 03-rewritten.md | 빈틈을 출처로 확인한 뒤 다시 쓴 설명 |
| 04-check-rewritten.md | 같은 점검의 두 번째 결과 |
| 05-coaching-log.md | 코칭 대화 앞부분(한 개념) |
| feynman-note-token.md | 다 채운 파인만 노트 |
| 06-note-check.md | `note_check.py` 결과 |
| 07-review-plan.md · 08-review-plan.ics | `review_plan.py` 결과(캘린더 가져오기용) |
