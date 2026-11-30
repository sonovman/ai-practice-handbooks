# 차트별 encoding 채널 (ztd-charts 0.13.1, `npx ztd-charts-cli info <종류>`로 확인)

| 종류 | 필수 | 선택 | 메모 |
|---|---|---|---|
| pie · donut | label, value | — | 2~4개 항목의 비중 |
| bar | x, y | series, line | x = 이름 열, y = 값 열. 목표선은 line |
| line · area | x, y | series, lower, upper | x = 날짜·순서 |
| waterfall | label, value | type | 합계 행: type 열 값 `"total"` (value 생략 가능). `options.startTotal`·`endTotal`도 있음 |
| timeline | label, start, end | group, status | 날짜("2026-11-01")·숫자 모두 됨, 같은 label은 한 줄 |
| sankey | source, target, value | dimensions | 넓은 표는 dimensions로 단계 열 지정 |
| funnel · waffle | label, value | — | |

모든 종류 공통 options: height, width, highlight, format, unit, locale, animate, showLabels, tooltip, ariaLabel, description …
카드: `card.number · title · subtitle · takeaway · level · source`.

다른 종류(트리맵·히트맵·캔들스틱 등 47종)는 `npx ztd-charts-cli example <종류>`의 예시를 그대로 본떠 쓴다.
