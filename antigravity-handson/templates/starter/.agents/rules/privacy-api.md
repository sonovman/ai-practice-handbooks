---
trigger: model_decision
description: 학생·고객 등 개인정보를 다루거나, 외부 AI API(OpenAI·Gemini·Claude 등)를 앱에 연결하거나, API 키를 저장할 때 적용한다.
---

# 개인정보·API 연결 규칙

1. 실제 개인정보 파일은 data/ 에 두고 .gitignore 에 data/ 가 있는지 확인한다.
2. API로 보내기 전 `python tools/pseudonym.py text "<보낼 글>" --map work/name-map.json` 로 가명 처리하고, 응답은 unmask 로 되돌린다.
3. 요청 본문은 `python tools/api_request.py ...` 미리보기로 무엇이 나가는지 사용자에게 보여 준 뒤 보낸다.
4. 출력 길이 제한은 Responses API의 max_output_tokens 를 쓴다. 'Unsupported parameter' 오류가 나면 공식 API 문서를 확인해 그 모델이 받는 매개변수로 고친다(옛 max_tokens·temperature 등).
5. 모델 이름은 코드에 박지 말고 설정(.env의 OPENAI_MODEL)으로 뺀다.
6. 앱 안에서 키를 저장할 때는 평문 JSON 대신 운영체제 보관함(Electron의 safeStorage, Windows 자격 증명 관리자)을 쓴다.
7. 작업이 끝나면 `python tools/project_check.py` 결과의 [실패]를 0으로 만든다.
