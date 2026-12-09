# JSON-LD 인물 표지 작성 규칙

Google의 ProfilePage 문서 기준(2026. 9. 8. 갱신본):
- ProfilePage 필수 `mainEntity`(Person 또는 Organization), 권장 `dateCreated`·`dateModified`
- Person 필수 `name`, 권장 `alternateName`·`description`·`identifier`·`image`·`sameAs`·`interactionStatistic`·`agentInteractionStatistic`
- 페이지의 주된 내용이 사이트와 관련된 한 사람이어야 합니다(블로그의 About Me, 직원 소개 페이지 등이 적합).

Google은 생성형 AI 검색에 구조화 데이터가 필수는 아니라고 밝힙니다. 그래도 리치 결과와 '이 페이지가 누구에 관한 것인지'를 기계가 확정하는 데 쓰이므로 정확하게 둡니다.

## 뼈대
```json
{
  "@context": "https://schema.org",
  "@graph": [
    {"@type": "ProfilePage", "@id": "<페이지 주소>#profilepage", "url": "<페이지 주소>",
     "inLanguage": "ko", "dateCreated": "YYYY-MM-DD", "dateModified": "YYYY-MM-DD",
     "mainEntity": {"@id": "<사이트 주소>#person"}},
    {"@type": "Person", "@id": "<사이트 주소>#person", "name": "이름", "alternateName": ["영문 이름"],
     "jobTitle": [...], "worksFor": {...}, "hasCredential": {...}, "alumniOf": [...], "memberOf": [...],
     "award": [...], "knowsAbout": [...], "sameAs": ["https://..."], "image": "https://..."},
    {"@type": "ScholarlyArticle", "name": "논문 제목", "author": [{"@id": "<사이트 주소>#person"}], "url": "https://doi.org/..."}
  ]
}
```

## 규칙
1. **같은 사람 = 같은 @id.** 국문·영문 페이지가 모두 `<사이트 주소>#person`을 씁니다. 페이지마다 이름 언어만 바꿉니다.
2. **sameAs는 그 사람 본인의 공식 프로필만.** GitHub, ORCID, 링크드인, 학회 회원 페이지, 소속 기관의 임원 소개 페이지 등. 뉴스 기사·검색 결과·남이 쓴 글은 넣지 않습니다.
3. **본문과 일치.** 화면에 없는 수상·학위·직함을 표지에만 넣지 않습니다.
4. **날짜는 사실대로.** dateModified는 사람이 프로필 내용을 고친 날. 링크만 더한 경우는 바꾸지 않아도 됩니다.
5. **이미지.** 정사각형 가까운 프로필 사진을 `https://` 전체 주소로. 없으면 비워 둡니다(지어낸 아바타 금지).
6. **논문.** DOI가 있으면 `url`에 `https://doi.org/...`. 공동 저자는 이름 문자열로.
7. **위키데이터.** 본인 항목을 직접 만드는 일은 이해 충돌·등재 기준 문제가 있습니다. 제3자가 만든 항목이 있으면 sameAs에 넣습니다.
