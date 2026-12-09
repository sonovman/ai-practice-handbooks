---
trigger: model_decision
description: 프로필·소개 페이지의 검색 노출, AI 검색 인용, 구조화 데이터, 사이트맵을 다룰 때 적용
---

# 프로필 SEO·GEO 규칙

- 페이지와 JSON-LD에는 본문에 적힌 사실만 넣습니다. 새 사실이 필요하면 사용자에게 묻고 '확인 필요'로 남깁니다.
- README·본문을 고치면 `python tools/build_profile.py`로 다시 굽고, `python tools/profile_audit.py`로 ❌가 없는지 보고합니다.
- sameAs에는 사용자가 확인한 본인 공식 프로필 주소만 넣습니다.
- 공개 점검 서버나 대행 서비스에 페이지를 보내지 않습니다. 공식 웹마스터 도구와 로컬 도구를 씁니다.
- 숨긴 글자, 키워드 반복, 같은 내용 페이지 대량 생성은 하지 않습니다.
