# 저장소 진단 결과

- 대상: `LAB/pc1/GitProjects/web-handbook`

| 수준 | 항목 | 내용 | 조치 |
|---|---|---|---|
| 정상 | Git 설치 확인 | git version 2.x |  |
| 정상 | 커밋 작성자 설정 | Alex Morgan <alex@example.com> |  |
| 참고 | 이 폴더 자체는 Git 저장소가 아닙니다 — 하위에 저장소가 있습니다 | web-handbook | 상위 관리 폴더라면 정상입니다. git 명령은 각 저장소 폴더로 들어가 실행하세요. |
| 경고 | 중복 폴더 구조로 보입니다 | 바깥 'web-handbook'에는 .git이 없고 안쪽 'web-handbook/web-handbook'이 진짜 저장소입니다 | 바깥 폴더에서 고친 파일은 저장소에 반영되지 않습니다. 의도한 구조가 아니면 안쪽 저장소만 쓰세요. |

**종합: 경고 있음**
