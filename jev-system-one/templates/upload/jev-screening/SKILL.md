---
name: jev-screening
description: 공개특허 목록을 TypeSafe Jev(System One)로 1차 스크리닝·기술분류하고 신뢰도로 사람 검토 순서를 나눌 때, 또는 Jev 질문(Noul·Choice·Score)을 설계할 때 사용.
---

# Jev 특허 스크리닝 (jev-screening)

Jev는 글을 쓰지 않고, 주어진 글(state)에 대해 정해 둔 질문에 **확률과 정해진 값**만 돌려주는 판단 전용 모델이다. 대량 1차 분류에 쓰고, 결합·계산·최종 판단은 코드와 사람이 맡는다.

## 1. 질문 설계 (spec JSON)
- 질문 타입: `noul`(예/아니오 확률 0~1, confidence 없음) · `choice`(선택지 1~255개 중 하나 + probabilities·confidence) · `score`(단계 1~10개, 0부터, 가중평균 score + confidence) · `box`(이미지 위치).
- 템플릿: `specs/patent-screen.json` — in_scope(Noul) · tech_domain(Choice) + domain_fits(동반 Noul) · overlap(Score).
- 사용자에게 대상 기술 구성요소를 받아 instructions·criteria를 영어 한 문장씩으로 쓰고(state는 한국어 가능), 한 질문에 판단 하나만 둔다.
- `python tools/jev_lint.py specs/<파일>.json` → 오류·경고 0까지 고친다. 자세한 규칙은 [references/question-design.md](references/question-design.md).

## 2. 실행
1. 자료 확인: CSV(번호·발명의명칭·요약·대표청구항)가 **공개 공보**인지 묻는다.
2. 모의 실행: `python tools/patent_screen.py data/<파일>.csv --spec specs/<파일>.json --mock --out work/` — 흐름·보고서만 확인(실제 Jev 아님).
3. 시험 실행: `.env`에 키가 있으면 `--limit 20 --order-check 5`로 실제 호출, 예상 비용과 결과를 보여 준다.
4. 기준값 맞추기: 사용자가 20건을 직접 판정하게 하고, 어긋난 건을 보며 routing 값을 함께 조정한다.
5. 전체 실행 → `work/screen-report.md` 요약을 쉬운 말로 설명하고, '변리사 우선 검토'·'사람 확인' 목록을 넘긴다.

## 3. 하지 않는 것
- 명세서·청구항·의견서·감정서 문장 생성(LLM·사람 몫), 겹침 점수를 침해·무효 결론으로 표현, 키를 화면·파일에 노출, 미공개 자료 전송.
