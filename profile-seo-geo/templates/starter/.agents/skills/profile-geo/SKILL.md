---
name: profile-geo
description: 개인 프로필 웹페이지를 검색엔진과 AI 검색이 믿고 인용하는 인물 정보 출처로 만든다. 크롤러 눈으로 진단, 본문 정적화, JSON-LD 인물 표지, 정규 주소·언어 대체, 사이트맵, 웹마스터 도구 등록, AI 노출 점검까지.
---

# 프로필 SEO·GEO

목표는 "검색 순위 조작"이 아니라 **기계가 이 사람을 정확히 알아보게 하는 것**입니다. 생성형 AI 검색도 결국 검색 색인과 크롤러가 읽은 글을 근거로 답하므로, 일반 SEO 기본기가 곧 GEO의 바탕입니다.

## 원칙
- 페이지와 표지(JSON-LD)에는 **본문에 실제로 적힌 사실만** 넣습니다. 수상·학위·직함을 부풀리거나 새로 지어내지 않습니다.
- 확실하지 않은 사실(날짜·기관명·URL)은 '확인 필요'로 남기고 사용자에게 묻습니다.
- 개인이 운영하는 공개 점검 서버나 '노출 보장' 서비스에 페이지를 넘기지 않습니다. 공식 도구(Search Console, Bing Webmaster Tools, 네이버 서치어드바이저)와 로컬 도구를 씁니다.
- 다른 사람의 이름을 빌린 가짜 언급·후기를 만들지 않습니다.

## 절차
1. **진단** — `python tools/profile_audit.py <페이지 또는 주소> --name "<이름>"`. 자바스크립트를 실행하지 않는 크롤러가 보는 글자 수, canonical, hreflang, JSON-LD를 봅니다. 도구가 없으면 `references/checklist.md`로 손 점검.
2. **사실표** — 본문(README·이력)에서 이름(한글·영문·표기 변형), 자격, 현직, 학력, 소속 단체, 수상, 논문, 다른 공식 프로필 주소(sameAs)를 뽑아 `seo/profile.json`에 적습니다(`references/profile.example.json`). 사용자가 확인하기 전에는 sameAs를 추측해 넣지 않습니다.
3. **본문 정적화** — 본문을 자바스크립트로 불러오는 페이지라면 HTML에 미리 구워 넣습니다(`python tools/build_profile.py`). ChatGPT·Claude·Perplexity 크롤러는 자바스크립트를 실행하지 않는다는 측정이 있습니다.
4. **머리말** — 설명(160자 안쪽), 전체 주소 canonical, hreflang(자기 자신 포함·전체 주소·x-default), Open Graph, JSON-LD(ProfilePage → Person, 언어별 페이지가 같은 `@id` 공유). 자세한 규칙은 `references/jsonld-guide.md`.
5. **사이트맵과 등록** — sitemap.xml을 만들고 Google Search Console·Bing Webmaster Tools(·네이버 서치어드바이저)에 소유 확인 후 제출. Search Console 설정의 'Search generative AI' 포함 상태를 확인합니다. `references/crawlers-and-tools.md`.
6. **바깥 신호** — GitHub 프로필의 웹사이트 칸, 학회·논문 DB·링크드인 등 공식 프로필에서 이 페이지로 연결하고, 같은 이름 표기·직함을 맞춥니다.
7. **점검과 기록** — 다시 `profile_audit.py`로 ❌ 0을 확인하고, 2~4주 뒤 `references/ai-visibility-test.md`의 질문으로 각 AI 검색에서 인용되는지 기록합니다.

## 산출물 형식
- 진단 보고: 항목 / 상태(✅⚠️❌) / 고칠 방법 표
- 바꾼 파일 목록과 이유 한 줄씩
- 사람이 할 일(소유 확인 토큰 받기, 사이트맵 제출, sameAs 주소 확인) 체크리스트

## 하지 말 것
- llms.txt·특수 마크업을 '노출 보장'처럼 설명하기(Google은 쓰지 않는다고 밝힘)
- 숨긴 글자·키워드 반복·같은 내용의 페이지 대량 생성
- noindex가 걸린 연락처 페이지를 사이트맵에 넣기
