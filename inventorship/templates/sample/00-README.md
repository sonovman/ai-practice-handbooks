# 시범 자료 안내 — 가상 발명 「블렌더 용기 자동 세척 구조」

회사·제품·인물(가람, 나래, 다온…)은 모두 지어낸 것입니다. 실제 사건과 관계없습니다.

| 순서 | 파일 | 무엇인가 | 어떻게 만들었나 |
|---|---|---|---|
| 0 | disclosure-blender.md | 가상 발명신고서 | 작성 |
| 1 | 01-interview-sheet.md | 인터뷰 질문지 | `disclosure_interview.py` 실제 출력 |
| 2 | 02-ledger-blank.csv → 03-report-blank.md | 빈 장부와 판별 결과(착상자 없음 경고) | 도구 실제 출력 |
| 3 | 04-ledger-first-draft.csv → 05-report-first-draft.md | 관례대로 적은 처음 장부와 결과(AI·관례 근거·외부인 누락 경고) | 장부는 작성, 결과는 도구 실제 출력 |
| 4 | 08-interview-log.md | 인터뷰 대화 앞부분(요소 E1·E3) | 이 핸드북을 작성한 AI(Claude)가 스킬 절차대로 한 번 진행한 기록. 답변자는 가상 |
| 5 | 06-ledger-final.csv → 07-report-final.md · .json | 인터뷰 뒤 장부와 잠정 결론 | 장부는 인터뷰 결과로 작성, 결과는 도구 실제 출력 |

명령(키트 폴더에서):

    python tools/disclosure_interview.py ../sample/disclosure-blender.md --sheet ../sample/01-interview-sheet.md --ledger ../sample/02-ledger-blank.csv
    python tools/inventorship_ledger.py ../sample/06-ledger-final.csv --report ../sample/07-report-final.md --json ../sample/07-report-final.json
