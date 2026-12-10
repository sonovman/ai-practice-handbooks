# 출처 — 핸드북 31편 청구범위 해석(claim-construction)

- 원본: https://sonovman.github.io/ai-practice-handbooks/claim-construction/ (저장소 같은 폴더 templates/starter)
- 이 폴더는 원본 키트의 .agents·tools·prompts·sample을 **고치지 않고** 옮겨 온 사본입니다(2026. 12. 10.).
- 53편에서의 쓰임: 사용자가 '필요하다'고 답한 뒤에만 정밀 분석 작업지시서로 맡깁니다(tools/deep_analysis.py, prompts/15~17).
- 원본 규칙(.agents/rules)은 사건 작업장에 설치하지 않습니다 — 모델이 스스로 판단해 바로 적용하면 '먼저 묻기'를 건너뛸 수 있기 때문입니다.
- 원본이 바뀌면 이 폴더를 원본으로 다시 덮어쓰고 `python tools/test_tools.py`와 각 키트 시험을 돌립니다.
