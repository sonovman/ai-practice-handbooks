# 02. 엑셀 표 → 차트 카드 (MCP 있는 Claude)

아래 표로 ztd-charts 차트 카드를 만들어 줘.
1. 먼저 이 표로 말할 수 있는 결론 후보 2개와 각각 맞는 차트 종류를 제안하고, 내가 고르면 진행해.
2. get_chart_schema로 그 종류의 채널 이름을 확인하고 JSON spec을 써(locale ko-KR, 강조 하나, card.title·subtitle·takeaway 25자 안팎).
3. takeaway에 숫자가 있으면 표로 계산한 식을 보여 줘.
4. validate_spec → render_chart로 PNG를 보여 주고, 강조 위치·합계·글자 잘림을 스스로 점검해 보고해.

[내 데이터]
(엑셀에서 표를 복사해 여기에 붙여 넣기)
