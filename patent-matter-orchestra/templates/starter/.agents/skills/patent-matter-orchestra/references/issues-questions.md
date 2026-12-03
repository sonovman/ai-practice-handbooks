# S2~S4 쟁점과 엔지니어 질문지

## 쟁점표 (case/issues.csv)
| 열 | 뜻 |
|---|---|
| id | I-01 … (번호를 다시 쓰지 않는다. 버리는 쟁점은 decision='버림') |
| phase | 예비(서면 전 가설) / 공방(상대방·심사관 서면에서 다툼) |
| element | 관련 구성(1A~) |
| issue | 다툼을 한 문장으로 |
| our_position / their_position | 각각 근거 위치와 함께. 우리 쪽 가설은 `[가설]` |
| source | 원문 위치(면·문단) |
| need_tech | 엔지니어에게 확인할 기술정보. 여러 개면 `|`로 |
| keywords | 서면에서 이 쟁점을 찾을 말 (`review_draft.py`가 누락 확인에 씀) |
| decision | G3·G4에서 사람이 정함: 주장 / 예비주장 / 보류 / 버림 |

## 예비 쟁점 찾는 법 (S2)
구성마다: ① 문언의 폭(기능적·정도 표현) ② 실시예와 청구항의 차이 ③ 상대 제품·선행기술에서 빠질 만한 구성 ④ 종전 진술(`prior_statements.csv`)과 부딪히는 곳 ⑤ 절차별 쟁점(심사: 신규성·진보성·기재불비 / 권리범위확인: 구성 대비·균등 / 침해소송: 손해·자유실시기술 항변).

## 질문지 (S3·S4)
- `python tools/question_gen.py make --due 2026-12-09` → `work/T3/questions.md`(엔지니어에게 보낼 문서)·`questions.csv`.
- `python tools/question_gen.py lint work/T3/questions.csv` — 법적 판단을 묻는 말, 유도 질문, 한 번에 여러 질문, 근거자료 칸 누락.
- 좋은 질문: "X-100 실물에서 버튼을 누르지 않고 커버만 돌렸을 때 잠금이 풀리는지(각도·횟수·영상)".
  나쁜 질문: "X-100이 구성 1F를 침해하죠?" — 법적 판단 + 유도.
- G2 승인 뒤 `work/T3/questions.csv`를 `case/questions.csv`로 복사하고 사람이 보낸다.
- 답변은 `case/answers.csv`: q_id, answer, respondent(가명 가능), date, evidence, confidence(확인/추정/모름).
- `python tools/answers_check.py` — 빠진 칸, 미회신, '추정' 답변 표시. '추정'은 요지서의 근거로 쓰기 전에 다시 확인.
- 숫자로 다툴 사실은 `case/facts.csv`(id, subject, keywords, value, unit, source)에 올린다. `brief_lint.py`가 서면의 숫자와 맞춘다.
