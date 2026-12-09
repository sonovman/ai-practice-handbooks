# 크롤러와 공식 도구 (2026. 12. 확인)

## AI·검색 크롤러
| 서비스 | robots.txt 이름 | 용도 | 자바스크립트 실행 |
|---|---|---|---|
| Google 검색·AI 개요·AI 모드·Gemini 그라운딩 | Googlebot | 검색 색인(생성형 AI 기능도 이 색인 기반) | 함 |
| Google 학습·그라운딩 제어 | Google-Extended | Gemini 학습 등 사용 여부(검색 순위와 무관) | — |
| Bing·Microsoft Copilot | bingbot | 검색 색인, Copilot 답변 근거 | 렌더링을 지원한다고 알려져 있으나, 자바스크립트로만 넣은 링크를 찾지 못했다는 실험 보고(2026) 있음 |
| ChatGPT 검색 | OAI-SearchBot | ChatGPT 검색 결과 노출 | 안 함(측정) |
| OpenAI 학습 | GPTBot | 모델 학습 | 안 함(측정) |
| ChatGPT 사용자 요청 | ChatGPT-User | 사용자가 시킨 열람, robots.txt가 적용되지 않을 수 있음 | 안 함(측정) |
| Claude 검색 | Claude-SearchBot | 검색 품질용 색인 | 문서에 없음 |
| Claude 사용자 요청 | Claude-User | 사용자가 물을 때 열람 | 문서에 없음 |
| Anthropic 학습 | ClaudeBot | 모델 학습 | 안 함(측정) |
| Perplexity | PerplexityBot / Perplexity-User | 색인 / 사용자 요청 열람 | 안 함(측정) |

'측정'은 Vercel·MERJ의 크롤러 트래픽 분석(2024. 12.)과 이후 실험 보고를 뜻합니다. 회사가 공식 문서로 밝힌 것은 아니므로, **중요한 본문은 HTML에 처음부터 들어 있게** 만드는 것이 안전합니다.

## robots.txt
- 사이트 루트(`https://호스트/robots.txt`)에만 유효합니다. 하위 폴더의 robots.txt는 읽지 않습니다.
- GitHub Pages 프로젝트 사이트는 루트가 `아이디.github.io`이므로, 루트 사이트 저장소(`아이디.github.io`)가 없으면 robots.txt가 없고 → 모든 크롤러 허용으로 처리됩니다.
- 인물 프로필은 대개 막을 이유가 없습니다. 학습용 크롤러(GPTBot, ClaudeBot, Google-Extended)만 막고 검색용(OAI-SearchBot, Claude-SearchBot, Googlebot, bingbot)은 열어 두는 선택도 가능합니다.

## 공식 도구
1. **Google Search Console** — 속성 추가 → 'URL 접두어'에 프로필 주소(예: `https://아이디.github.io/저장소/`) → 'HTML 태그'로 소유 확인(`google-site-verification` 메타). 사이트맵 → `sitemap.xml` 제출. URL 검사 → 색인 생성 요청. 설정 → **Search generative AI**에서 포함 상태 확인(2026. 8. 31. 전 세계 제공). 실적 → 생성형 AI 보고서.
2. **Bing Webmaster Tools** — Search Console에서 가져오기 또는 `msvalidate.01` 메타. 사이트맵 제출. **AI Performance**에서 Copilot·Bing AI 요약 인용 확인(2026. 2. 공개 미리 보기, 6월 기능 확장).
3. **네이버 서치어드바이저** — 웹마스터 도구 → 사이트 등록 → HTML 태그(`naver-site-verification`). github.io 하위 경로 등록이 되는지는 '확인 필요'. 안 되면 루트 사이트 저장소를 만든 뒤 루트를 등록합니다.
4. **구조화 데이터 점검** — Google 리치 결과 테스트, Schema Markup Validator(validator.schema.org).

## 쓸모가 적은 것
- **llms.txt** — Google 검색은 쓰지 않으며 도움도 해도 없다고 공식 가이드에 적혀 있습니다. 게다가 사이트 루트에 두는 제안이라 프로젝트 사이트 하위 폴더에서는 위치부터 맞지 않습니다.
- '노출 보장' AEO·GEO 대행, 인위적인 브랜드 언급 만들기 — Google 가이드가 필요 없다고 명시.
