# 03. HTML 대시보드 한 장 (Claude Code · Codex · Antigravity — 이 키트 폴더에서)

AGENTS.md를 따라 data/ 의 표 세 개(achievement.tsv, pl.tsv, schedule.tsv)로 대시보드를 만들어 줘.
- 각각 tools/table_to_spec.py로 뼈대를 만들고(달성률은 bar, 손익은 waterfall 시작·끝 합계, 일정은 timeline),
- tools/spec_lint.py → npx ztd-charts-cli@0.13.1 validate → render 로 확인한 뒤,
- tools/make_dashboard.py 로 work/dashboard.html 을 만들어.
- 같은 폴더에 ztd-charts-html.js 가 없으면 받는 주소만 알려 주고, 내려받기는 내 승인을 받아.
