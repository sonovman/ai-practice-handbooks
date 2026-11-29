---
trigger: model_decision
description: TypeSafe Jev API를 호출하거나 질문(spec)을 설계·수정할 때, 특허 목록을 외부 API로 보내기 전에 적용한다.
---

# Jev 호출 안전 규칙

1. 보낼 자료가 공개 공보인지 확인한다. 미공개·의뢰인 자료면 멈추고 사용자에게 묻는다.
2. `python tools/jev_lint.py <spec>`가 오류 0인지 확인한다.
3. 처음 실행은 `--mock`(모의)으로 흐름을 보고, 실제 호출은 `--limit 20`으로 시작해 예상 비용을 보여 준다.
4. 기준값(drop_below·keep_above·risk_review)은 사람이 판정한 표본 20~50건과 비교해 정한다. 임의로 바꾸지 않는다.
5. 결과 보고서의 '겹침 점수'를 침해·무효 결론처럼 쓰지 않는다.
