---
name: md-office
description: 마크다운 보고서를 Word(.docx)로 바꾸거나 Marp 발표 슬라이드로 만들 때 사용한다. 보고서 변환, 워드 파일, 발표 자료, 슬라이드 요청에 쓴다.
---

# 마크다운 → Word · 슬라이드

## Word(.docx)
1. 원본 마크다운 파일 이름을 확인한다.
2. `python .claude/skills/md-office/scripts/md2docx.py <파일>.md` 를 실행한다(표준 라이브러리만, 설치 불필요).
3. 출력 줄의 제목·표 개수가 원본과 맞는지 확인하고 파일 이름을 알려 준다.
4. PDF가 필요하면 "Word에서 열어 다른 이름으로 저장 → PDF"를 안내한다. pandoc이나 Anthropic 문서 스킬(docx·pdf)이 설치돼 있으면 그쪽을 써도 된다.

## Marp 슬라이드
1. 첫 줄부터 아래 머리말을 넣고, 장마다 `---`로 나눈다. 한 장에 글머리 5줄 이하.
```
---
marp: true
theme: default
paginate: true
---
```
2. `slides.md`로 저장하고, VS Code의 Marp for VS Code 확장으로 미리 보게 안내한다.
3. PDF·PPTX가 필요하면 Node.js가 있는 PC에서 `npx @marp-team/marp-cli slides.md --pdf` (또는 `--pptx`)를 안내한다.

## 하지 말 것
- 변환 도구가 없는데 "변환했습니다"라고 말하기. 실제 생성된 파일을 확인하고 보고한다.
