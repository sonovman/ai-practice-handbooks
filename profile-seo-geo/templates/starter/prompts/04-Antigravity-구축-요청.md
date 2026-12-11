# 04 Antigravity에서 처음부터 만들게 하기 (계획 모드)

이 폴더는 GitHub Pages로 공개한 내 프로필 저장소야. README.md(국문)·README.en.md(영문)를 자바스크립트로 불러와 보여 주고 있어.
검색엔진과 AI 검색이 나를 정확히 알아보게 다음을 해 줘. Python 표준 라이브러리만 써.

1) seo/profile.json — README에 적힌 사실만으로 인물 사실표(이름 표기들, 자격, 현직, 학력, 소속, 수상, 논문). 없는 사실은 넣지 말고 나에게 물어봐.
2) tools/build_profile.py — README를 HTML로 바꿔 index.html·en.html의 <!-- seo:body:start/end --> 사이에 미리 넣고,
   <!-- seo:head:start/end --> 사이에 description·전체 주소 canonical·hreflang(자기 참조·x-default)·Open Graph·
   JSON-LD(ProfilePage→Person, 두 언어가 같은 @id)를 넣고, sitemap.xml을 만들어. --check 옵션으로 최신 여부 확인.
3) tools/profile_audit.py — 자바스크립트를 실행하지 않고 HTML만 읽어 위 항목을 ✅⚠️❌ 표로 점검.
4) tools/test_tools.py — 위 도구 시험. 만든 뒤 실행해서 통과하는 걸 보여 줘.
5) 기존 자바스크립트 화면은 그대로 동작해야 하고, README 내용 자체는 바꾸지 마.

먼저 계획(바꿀 파일, 새 파일, 각각의 이유)을 보여 주고, 내가 승인하면 진행해. 커밋은 내가 할게.
