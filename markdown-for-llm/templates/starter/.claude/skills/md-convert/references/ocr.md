# 스캔 PDF 처리(OCR) — 로컬 우선

## 1. 스캔 PDF인지 먼저 판별
- PDF에서 글자를 마우스로 끌어 선택해 본다. 선택이 안 되면 글자층이 없는 스캔본이다.
- MarkItDown 결과가 비어 있거나 `## Page 1`, `## Page 2` 만 남으면 스캔본이다. `md_check.py` 가 **멈춤**으로 알려 준다.
- MarkItDown 기본 PDF 변환에는 OCR이 없다. 스캔본은 다른 길이 필요하다.

## 2. 경로 고르기 (위에서부터)
| 순서 | 경로 | 문서가 밖으로 나가나 | 언제 |
| --- | --- | --- | --- |
| ① | 원본 텍스트 PDF·워드를 다시 구한다 | 아니오 | 언제나 가장 먼저 |
| ② | markitdown-ocr + **내 PC의 비전 모델**(Ollama 등 OpenAI 호환 로컬 서버) | 아니오 | 기밀 문서, GPU가 있는 PC |
| ③ | OCRmyPDF + Tesseract(한국어 kor 데이터)로 글자층을 입힌 뒤 MarkItDown | 아니오 | GPU 없이 대량 처리 |
| ④ | markitdown-ocr + **회사가 계약한** 클라우드 비전 모델(OpenAI·Azure OpenAI API) | 예 | 사내 규칙이 허용할 때만 |
| ⑤ | Azure Document Intelligence(`-d`) / Content Understanding(`--use-cu`) — 회사 Azure 구독 | 예 | 복잡한 표·대량, 비용 승인 후 |

개인이 운영하는 공개 OCR 사이트·중계 서버는 쓰지 않는다.

## 3. markitdown-ocr 설치와 사용
```powershell
uv pip install markitdown-ocr openai
markitdown --list-plugins        # "ocr" 이 보여야 한다
```
```python
from markitdown import MarkItDown
from openai import OpenAI

# ② 로컬: Ollama 같은 OpenAI 호환 서버(내 PC). 모델은 비전 지원 모델로.
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
md = MarkItDown(enable_plugins=True, llm_client=client, llm_model="<내 PC의 비전 모델 이름>")
print(md.convert_local("scanned.pdf").markdown)
```
- **주의: `llm_client` 를 빠뜨리면 오류 없이 OCR이 건너뛰어진다.** 결과가 또 비면 이것부터 확인.
- 스캔 쪽은 300 DPI 그림으로 바꿔 모델에 보낸다. 결과는 `*[Image OCR] … [End OCR]*` 로 감싸 들어온다.
- 모델이 읽은 글자는 틀릴 수 있다. 숫자·고유명사는 반드시 원본과 대조한다.
- **명령줄(CLI)이 아니라 Python으로 실행한다.** 플러그인 안내문에 `--llm-client` 옵션 예시가 있지만, MarkItDown 0.1.10 명령줄에는 이 옵션이 없어 `unrecognized arguments` 오류가 난다(2026. 12. 시험). `--use-plugins` 만 주면 OCR 없이 `## Page N` 만 나온다.

## 4. OCRmyPDF 경로(③) 요약
- Tesseract(한국어 데이터 포함)와 Ghostscript를 먼저 설치해야 한다. Windows에서는 설치가 길어 초보자에게는 ②가 쉽다.
- `ocrmypdf -l kor+eng scanned.pdf scanned_ocr.pdf` → `markitdown scanned_ocr.pdf -o scanned.md`
- 설치법은 OCRmyPDF 공식 문서(https://ocrmypdf.readthedocs.io/)를 따른다.

## 5. 그림·차트
- OCR은 그림 속 **글자**를 읽을 뿐 그래프의 의미를 정확히 옮기지 못할 수 있다.
- 그림이 핵심인 문서는 변환하지 말고 원본 PDF(또는 해당 쪽 캡처)를 AI에 함께 준다.
