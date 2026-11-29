# 스킬 패키지 표준 요약 (Agent Skills, 2026. 11. 확인)

## 폴더
```
skill-name/
├── SKILL.md        필수: 머리말 + 절차
├── scripts/        선택: 실행 코드
├── references/     선택: 필요할 때만 읽는 긴 자료
├── assets/         선택: 양식·데이터
└── (templates/, examples/ 등 자유)
```
- SKILL.md는 폴더 바로 아래. 폴더를 한 겹 더 넣지 않는다.
- 본문에서 다른 파일은 스킬 폴더 기준 상대 경로로, 한 단계 깊이까지만 가리킨다.

## 머리말 필드
| 필드 | 필수 | 규칙 |
|---|---|---|
| name | 예 | 1~64자, 영문 소문자·숫자·하이픈, 하이픈으로 시작·끝·연속 금지, 폴더 이름과 같게 |
| description | 예 | 1~1024자, 무엇을 + 언제. claude.ai 업로드는 200자 이하 |
| license · compatibility · metadata · allowed-tools | 아니요 | compatibility 500자 이하, allowed-tools는 실험적 |

- `triggers:` 같은 필드는 표준에 없다. 호출 조건은 description 문장에 쓴다.
- `disable-model-invocation`(Claude Code·Cursor), `paths`(Cursor) 같은 제품 전용 필드는 그 제품에서만 동작한다.

## 읽히는 순서(점진적 공개)
1. 이름표(name+description, 약 100토큰) — 모든 스킬이 대화 시작 때 올라감
2. 본문(5,000토큰 안쪽 권장, 500줄 안쪽) — 스킬을 쓰기로 했을 때
3. scripts·references·assets — 본문이 가리킬 때만
