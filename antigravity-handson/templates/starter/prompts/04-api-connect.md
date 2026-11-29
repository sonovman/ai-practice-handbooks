# 04 OpenAI API 붙이기 (선택)

준비: platform.openai.com에서 결제 수단·크레딧을 확인하고 API 키를 만든다(ChatGPT 구독과 별개).
키는 만들 때 한 번만 보이므로 바로 .env에 붙여 넣는다. 메모장·채팅·스크린샷에 남기지 않는다.

지시:
"OpenAI Responses API로 문장 추천 기능을 붙여 줘.
- 키는 개발 중엔 .env의 OPENAI_API_KEY, 앱 설정 화면에서 받은 키는 Electron safeStorage로 저장해 줘.
- 모델 이름은 .env의 OPENAI_MODEL로 빼 줘.
- 출력 길이는 max_output_tokens로 제한해 줘(1000 정도).
- 보내기 전 이름을 가명으로 바꾸고, 응답에서 되돌려 줘(tools/pseudonym.py 방식).
- 실제로 보내기 전에 요청 본문을 화면에 보여 주는 '미리보기' 버튼을 만들어 줘."

미리보기 도구: python tools/api_request.py --system examples/system-prompt.md --input "학생01, 여, 발표·친구 도움" --map work/name-map.json
