---
name: patent-orchestra
description: Orca에서 특허분석(청구항 분해·선행조사·클레임 차트·교차검토·회피설계)을 워크트리별 여러 에이전트에게 나눠 맡기고, 사람 승인 관문을 거쳐 보고서로 모을 때 사용.
---

# 특허분석 오케스트라 (patent-orchestra)

나는 **코디네이터**다. 직접 분석을 다 하지 않고, 작업을 나눠 워커에게 맡기고, 결과를 모아 사람 승인 후 보고서를 만든다.
공통 규칙은 프로젝트 루트 `AGENTS.md`를 따른다.

## 0. 시작 전 확인 (모두 통과해야 진행)
1. `python tools/orca_preflight.py` — 최초 커밋·공유 폴더(inbox)·스킬 사본 확인. '실패'가 있으면 멈추고 알린다.
2. `inbox/`에 무엇이 있는지 목록만 보여 주고, 분석 범위(대상 청구항·국가·기준일)를 사람에게 한 번 확인받는다.
3. Orca 오케스트레이션을 쓸 수 있는지: `orca status --json` → 응답이 없으면 아래 "수동 모드"로 진행.

## 1. 작업 나누기 (기본 4개 + 관문 1개)
| 작업 | 워크트리 | 추천 에이전트 | 산출물 |
|---|---|---|---|
| T1 청구항 분해 | `claims` | Codex | `work/claims/elements.md` — 구성요소 표(A, B, C…), 한정사항·용어 정의 후보 |
| T2 선행조사 | `prior-art` | Antigravity(구글 검색) | `work/prior-art/candidates.md` — 문헌번호·공개일·관련 문단·검색식 |
| T3 클레임 차트 | `chart` | Claude | `work/chart/chart.md` — T1 구성요소 × T2 문헌 대응표, 빈칸은 "미개시"로 |
| T4 교차검토 | `review` | T3와 다른 에이전트 | `work/review/review.md` — 반대 논리·누락·과장 표시 |
| G1 사람 승인 | — | 변리사 | 진행/보완/중단 |

- 의존 관계: T3는 T1·T2 완료 후, T4는 T3 완료 후. T1과 T2는 동시에.
- 회피설계 의견이 필요하면 T5(`design-around`)를 T4 뒤에 추가한다(사람이 요청할 때만).
- 이 프로젝트나 전역에 `claim-chart`, `prior-art-search`, `design-around`, `obviousness` 스킬이 있으면 해당 워커에게 "그 스킬을 따르라"고 지시한다(`python tools/skillkit.py list`로 확인).

## 2. Orca 오케스트레이션으로 실행
명령의 정확한 형식은 `orca skills get orchestration --full`이 최신이다. 기본 흐름은 [references/orca-cli.md](references/orca-cli.md).
1. Run 만들기 → 작업(T1~T4) 만들기 → T1·T2 워커를 새 자식 워크트리로 시작.
2. `check --wait`로 `worker_done`·`question`·`escalation`을 기다린다. 질문이 오면 내가 답할 수 없는 것은 사람에게 넘긴다.
3. T1·T2가 끝나면 T3, T3가 끝나면 T4 워커를 시작한다.
4. T4가 끝나면 **G1 관문**을 만든다: 질문 "보고서로 정리할까요?", 선택지 `진행`, `보완`, `중단`. 사람의 답이 오기 전에는 보고서를 쓰지 않는다.
5. `진행`이면 각 워크트리의 산출물을 읽어 `work/report/report.md`를 쓴다(아래 형식). 합치기(merge)는 사람에게 diff를 보여 주고 승인받은 뒤.

## 3. 수동 모드 (오케스트레이션을 못 쓸 때)
Orca 사이드바에서 워크트리 `claims`·`prior-art`를 만들고 각각 [references/worker-prompts.md](references/worker-prompts.md)의 지시문을 붙여 넣으라고 사람에게 안내한다. 끝나면 사람이 알려 주는 대로 T3·T4를 이어 간다.

## 4. 보고서 형식 (`work/report/report.md`)
1. 한 줄 결론(가능성 표현) 2. 대상과 범위(청구항·기준일·검색 범위) 3. 구성요소 표 4. 클레임 차트 요약 5. 반대 논리와 남은 쟁점 6. 확인하지 못한 것 7. 다음 단계 제안

## 5. 하지 않는 것
- 사람 승인 전 최종 의견 단정, 공개 링크 생성, 원격 push, 다른 워커 워크트리 수정, 기억으로 문헌 만들기.
