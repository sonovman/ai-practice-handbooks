---
name: ztd-chart-maker
description: 엑셀 표나 CSV를 ztd-charts JSON spec으로 바꿔 보고서형 차트 카드와 HTML 대시보드를 만들 때 사용한다. 차트 고르기, 채널 이름, 강조 하나, 한 줄 결론, 검사와 렌더 확인까지.
---

# 보고서형 차트 만들기 (ztd-charts)

규칙은 하나: **카드 하나가 한 가지를 말한다** — 강조 하나, 굵은 결론 한 줄.

## 1. 질문부터
표를 보고 사용자에게 "이 차트로 말하고 싶은 한 가지"를 묻는다(모르면 후보 2개를 제안). 질문에 맞는 종류는 `references/chart-picker.md`.

## 2. 뼈대 만들기
- 이 폴더 키트: `python tools/table_to_spec.py data/표.tsv --type <종류> --title "…" --takeaway "…" --out work/이름.json`
- MCP가 있으면: `get_chart_schema`로 채널·예시 확인, 또는 `suggest_chart`(csv 입력)로 후보를 받는다. 추천은 출발점일 뿐 — 합이 의미 없는 값(달성률·평균·단가)을 파이로 추천하면 막대로 바꾼다.
- 채널 이름은 `references/channels.md`. 막대·라인은 x·y, 파이·도넛은 label·value.

## 3. 강조와 결론
- `options.highlight`: 결론이 가리키는 항목 하나. 데이터에 실제로 있는 값인지 확인.
- `card.takeaway`: 25자 안팎. 숫자는 표로 계산해 확인(예: 420/940 = 45%).
- `options.locale: "ko-KR"`, 단위는 `options.unit`과 `card.subtitle`("단위: 만원").

## 4. 검사 → 그려서 보기 (생략 금지)
```
python tools/spec_lint.py work/이름.json
npx ztd-charts-cli validate work/이름.json --locale ko        # 또는 MCP validate_spec
npx ztd-charts-cli render work/이름.json --out work/이름.png --theme light --locale ko   # 또는 MCP render_chart
```
그림에서 확인: 강조가 맞는 항목에 갔는지, 합계·총계가 맞는지, 글자가 잘리지 않는지. **검사 통과 ≠ 그림이 맞음**.

## 5. 결과물
- React 앱: `<Chart spec={spec} />` 또는 `ztd-charts-cli snippet`으로 컴포넌트 코드.
- HTML 한 장: `python tools/make_dashboard.py work/*.json --title "…" --out work/dashboard.html` + 같은 폴더에 `ztd-charts-html.js`.
- 이미지: render의 PNG/SVG를 보고서·슬라이드에.

## 하지 않는 일
- 강조 여러 개, 무지개색, 결론 없는 카드.
- 버전 고정 없는 `npx ztd-charts-mcp`, `@main` CDN, 내부망 URL을 MCP에 넘기기.
