# 시범 자료 — 작성자 프로필(sonovman/CS_profile)에 실제로 적용한 결과

모두 2026. 12. 10. 이 키트의 도구로 실제로 만든 출력입니다. 지어낸 값은 없습니다.

| 파일 | 내용 |
|---|---|
| 01-audit-before.md | 바꾸기 전 `profile_audit.py` 점검(국문 ❌5 · 영문 ❌5) |
| 02-audit-after.md | `build_profile.py`로 구운 뒤 점검(❌0, ⚠️2 = sameAs 1개·사진 없음) |
| 03-jsonld-ko.json | 국문 페이지에 들어간 JSON-LD(ProfilePage → Person + 논문 4편) |
| 04-sitemap.xml | 언어 대체를 넣은 사이트맵 |
| 05-crawler-view.md | 자바스크립트를 실행하지 않을 때 보이는 글: 73자 → 7,702자 |
| 06-nojs-screenshot.png | 자바스크립트를 끈 브라우저(Chromium, 1280px)로 본 국문 페이지 |
| 07-changed-files.txt | 프로필 저장소에서 바뀐 파일 목록 |

확인하지 못한 것: 실제 공개 주소(sonovman.github.io)는 이 작업 환경의 네트워크 설정상 열 수 없어, 점검은 저장소의 파일과 로컬 서버(http://localhost)로 했습니다.
검색엔진 색인·AI 검색 인용 여부는 게시 뒤 2~4주가 지나야 확인할 수 있어 이 시범에 들어 있지 않습니다.
