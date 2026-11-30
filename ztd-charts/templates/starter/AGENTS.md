# AGENTS.md — ztd-charts로 보고서형 차트를 만드는 작업 폴더의 약속

Claude Code · Codex · Antigravity · Gemini CLI가 이 폴더에서 먼저 읽는 규칙입니다. 짧게 유지합니다.

## 기본
- 답과 보고는 한국어로. 모르면 추측하지 말고 묻는다.
- 차트는 ztd-charts JSON spec(`type · data · encoding · options · card`)으로 만든다. 다른 차트 라이브러리(Chart.js, Recharts 등)를 새로 들이지 않는다.

## 카드 하나에 하나
- 강조(`options.highlight`)는 이야기하려는 항목 하나만. 나머지는 중립색 그대로.
- 결론 한 줄은 `card.takeaway`에 25자 안팎으로 쓴다. 차트 설명이 아니라 데이터의 결론("검색 광고가 유입의 45%").
- 숫자가 들어간 결론은 원본 표로 직접 계산해 맞는지 확인한다.

## 만드는 순서 (생략 금지)
1. 표를 보고 질문을 정한다(비중? 순위? 증감? 일정? 흐름?).
2. 뼈대: `python tools/table_to_spec.py data/표.tsv --type <종류> --out work/이름.json` 또는 MCP `get_chart_schema`.
3. 점검: `python tools/spec_lint.py work/*.json` → 공식 검사 `npx ztd-charts-cli validate work/이름.json --locale ko` 또는 MCP `validate_spec`.
4. 그려 보고 눈으로 확인: `npx ztd-charts-cli render work/이름.json --out work/이름.png --theme light --locale ko` 또는 MCP `render_chart`. 검사를 통과해도 그림이 틀릴 수 있다(예: 폭포 합계).
5. 모아서: `python tools/make_dashboard.py work/*.json --out work/dashboard.html`.

## 채널 이름 (자주 틀림)
- 막대·라인·영역: `x`(이름·날짜) · `y`(값). 파이·도넛: `label` · `value`.
- 폭포: `label` · `value` · `type` — 합계 행은 type 열에 `"total"`. `isTotal`은 읽지 않는다.
- 타임라인: `label` · `start` · `end`. 생키: `source` · `target` · `value`.
- 모르면 `npx ztd-charts-cli info <종류>`.

## 안전
- 패키지는 버전을 고정해 쓴다: `ztd-charts-mcp@0.13.1`, `ztd-charts-cli@0.13.1`.
- HTML 번들은 같은 폴더의 `ztd-charts-html.js` 파일이나 커밋 해시로 고정한 주소만. `@main` 주소는 쓰지 않는다.
- 사내 데이터 주소(내부망 URL)를 MCP에 넘기지 않는다. 필요하면 CSV로 내려받아 `csv`로 넘긴다.
