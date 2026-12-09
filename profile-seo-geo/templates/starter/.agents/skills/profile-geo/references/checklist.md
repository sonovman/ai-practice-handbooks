# 프로필 SEO·GEO 점검표

`tools/profile_audit.py`가 자동으로 보는 항목(★)과 사람이 보는 항목을 함께 적었습니다.

## A. 크롤러가 읽을 수 있나
- [ ] ★ 자바스크립트 없이 본문이 보인다(브라우저에서 자바스크립트를 끄거나 `view-source:`로 확인). 300자 이상, '불러오는 중'만 보이지 않는다.
- [ ] ★ `<meta name="robots" content="noindex">`가 없다(연락처처럼 일부러 숨긴 페이지 제외).
- [ ] 사이트 루트의 robots.txt가 검색 크롤러를 막지 않는다. GitHub Pages 프로젝트 사이트(`아이디.github.io/저장소/`)는 robots.txt를 둘 수 없으므로 루트 사이트가 없으면 '없음 = 모두 허용'.
- [ ] 페이지가 Search Console URL 검사에서 '색인 생성됨'이고 스니펫이 허용된다.

## B. 누구에 대한 페이지인지 분명한가
- [ ] ★ `<title>`에 이름과 핵심 직함(10~70자).
- [ ] ★ 설명(meta description) 50~160자, 이름·자격·현직 포함.
- [ ] ★ h1이 하나이고 이름이 들어 있다.
- [ ] 본문 첫머리에 "누가, 무엇을 하는 사람인지" 한 문장(정의 문장).
- [ ] 이름 표기를 한 가지로 정하고(예: ChinSu Lee) 다른 표기는 alternateName에 모은다.

## C. 주소 정리
- [ ] ★ canonical이 `https://`로 시작하는 전체 주소, 자기 자신.
- [ ] ★ 언어별 페이지가 hreflang으로 서로를 가리키고 자기 자신도 포함, 전체 주소, x-default 하나.
- [ ] sitemap.xml에 색인할 페이지만(언어 대체 포함), lastmod는 실제 수정일.

## D. 기계용 인물 표지(JSON-LD)
- [ ] ★ 문법 오류 없음, ProfilePage의 mainEntity가 Person.
- [ ] ★ Person에 name, @id(언어별 페이지가 같은 값), sameAs(공식 프로필 2개 이상 권장), image.
- [ ] 표지 내용이 화면 본문과 일치(본문에 없는 수상·학위 금지).
- [ ] Google 리치 결과 테스트와 Schema Markup Validator에서 오류 없음.

## E. 바깥 신호
- [ ] GitHub 프로필 'Website' 칸, 학회·논문 DB·링크드인 등에서 이 페이지로 연결.
- [ ] 여러 곳의 직함·소속·이름 표기가 서로 같다.

## F. 측정
- [ ] Search Console: 실적 → 'Search generative AI' 보고서, 설정 → Search generative AI 포함 상태.
- [ ] Bing Webmaster Tools: AI Performance(Copilot 인용).
- [ ] 2~4주마다 `ai-visibility-test.md` 질문 기록.
