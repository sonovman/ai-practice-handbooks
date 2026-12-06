---
name: md-convert
description: 문서(PDF·워드·엑셀·PPT·HTML)를 LLM 입력용 Markdown으로 바꾸고 점검한다. MarkItDown 설치(uv)·일괄 변환·스캔 PDF OCR·Claude Code MCP·숫자 대조를 안내. 'md로 바꿔', '마크잇다운' 요청에 사용.
---

# md-convert — 문서를 AI가 읽기 좋은 Markdown으로

문서를 그대로 AI에 올리지 않고, 먼저 **Markdown(.md)으로 바꾸고 → 기계 점검 → 사람 보정**한 뒤 넘기게 돕는다.
변환 도구는 Microsoft MarkItDown(MIT, 내 PC에서 동작)을 기본으로 쓴다.

## 지킬 것 (항상)
1. **원본은 읽기만.** 연습용 복사본 폴더에서 시작하고, 결과는 원본 밖의 새 폴더에 쓴다.
2. **웹 변환 사이트·개인이 운영하는 공개 서버에 문서를 올리지 않는다.** 변환은 내 PC(로컬)에서 한다.
3. 회사 문서는 AI에 넣어도 되는지 **사내 규칙을 먼저 묻는다.** 모르면 진행하지 말고 사용자에게 확인을 요청한다.
4. 클라우드 OCR(외부 비전 모델, Azure 등)은 문서가 밖으로 나가므로 **사용자가 명시적으로 승인했을 때만** 안내한다. 기본은 로컬 OCR.
5. 금액·날짜·합계는 **원본과 대조**하기 전에는 확정값으로 쓰지 않는다.
6. 설치 명령은 바뀔 수 있다. 안내할 때 "공식 README와 비교하라"를 덧붙인다.

## 실행 환경 판단
- **명령을 실행할 수 있는 곳**(Claude Code, Codex, Antigravity, Claude 앱의 코드 실행): 아래 절차를 직접 실행한다.
- **실행할 수 없는 곳**(일반 채팅): 사용자의 OS와 폴더에 맞춘 명령을 만들어 주고, 사용자가 붙여 넣은 .md를 3단계 기준으로 점검한다.

## 절차
### 1. 준비 확인 — 한 번에 묻는다
- 대상 문서 종류(PDF·워드·엑셀·PPT…), 복사본 폴더 위치, 결과 폴더 위치, OS(Windows/Mac), 사내 규칙 확인 여부.
- `markitdown --version` 으로 설치 확인. 없으면 `references/install-windows.md`(Windows) 순서로 안내한다.
  핵심: **`markitdown[all]`** 으로 설치해야 PDF·워드·엑셀 변환기가 함께 들어온다(기본 설치만 하면 PDF에서 MissingDependency 오류).

### 2. 변환
- 한 파일: `markitdown "입력 파일.pdf" -o "결과폴더\입력 파일.pdf.md"` — 띄어쓰기가 있는 이름은 반드시 큰따옴표.
- 폴더 전체: 키트에 `tools/md_batch.py`가 있으면 `python tools/md_batch.py --in <복사본> --out <결과>`. 없으면 파일마다 1줄씩.
- Python에서는 `MarkItDown().convert_local(path)` 처럼 **로컬 파일 전용 함수**를 쓴다(`convert()`는 URL도 열 수 있어 범위가 넓다).

### 3. 점검 (기계 → 사람)
- `python scripts/md_check.py <결과폴더> --numbers numbers.csv` (이 스킬 폴더의 scripts/ 또는 키트 tools/).
- 판정 읽는 법 — 자세히는 `references/checklist.md`:
  - **멈춤**: 빈 결과·'## Page N'만 남음 → 글자층 없는 **스캔 PDF**. `references/ocr.md`로 간다.
  - **확인**: 제목(#) 없음(PDF에 흔함) · 표 칸 수 어긋남 · 표 머리줄 비어 있음(워드 표에 흔함) · 그림 있음(그림 속 숫자 누락).
- 사람은 결과를 메모장/VS Code로 열어 원본과 나란히 놓고, numbers.csv의 마지막 칸(O/X)을 채운다.

### 4. 보정
- 큰 제목 앞에 `#`, 소제목 앞에 `##`.
- 비어 있는 표 머리줄을 지우고 실제 머리글 아래에 `| --- |` 줄을 둔다.
- 중요한 그림은 `> [그림] 항목별 집행률: 심판·소송 대응 104.2%로 유일하게 초과` 같은 **한 줄 설명**을 적는다. 그림이 핵심인 문서는 원본 PDF를 함께 준다.
- 머리글·바닥글·쪽 번호 반복 줄은 지운다(토큰 절약).

### 5. AI에 넘기기
- 플랫폼별 방법은 `references/platforms.md`(Claude·ChatGPT·Gemini·M365 Copilot·Claude Code MCP).
- 넘길 때 첫 줄에 출처를 적게 한다: `> 원본: 2026 예산 보고.pdf (변환: MarkItDown 0.1.x, 숫자 대조 완료)`.

## 보고 형식
① 변환 결과(성공·실패·빈 결과 개수) ② 점검에서 나온 멈춤·확인 항목 ③ 사람이 대조해야 할 숫자 수 ④ 다음 할 일 1개.

## 참고 파일
- `references/install-windows.md` — uv 설치, 가상환경, `[all]`, `uv tool install`, 자주 나는 오류
- `references/ocr.md` — 스캔 PDF 판별과 로컬 우선 OCR 경로
- `references/platforms.md` — 각 AI에서 .md 쓰는 법, Claude Code MCP 연동
- `references/checklist.md` — 실무 적용 체크리스트
- `scripts/md_check.py` — 변환 결과 점검(표준 라이브러리만)
