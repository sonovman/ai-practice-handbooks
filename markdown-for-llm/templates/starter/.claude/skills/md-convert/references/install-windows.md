# Windows에서 uv로 MarkItDown 설치하기 (2026. 12. 확인)

> 확인한 판: uv 0.13.x, MarkItDown 0.1.10(Python 3.10~3.14 지원), markitdown-mcp 0.0.1a9, markitdown-ocr 0.1.3.
> 명령은 바뀔 수 있으니 설치 전에 공식 README(https://github.com/microsoft/markitdown)와 비교한다.

## 0. uv 설치 (한 번만)
PowerShell을 열고 둘 중 하나:
```powershell
winget install --id=astral-sh.uv -e
```
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
설치 뒤 **PowerShell 창을 닫았다 다시 열고** `uv --version` 으로 확인.

## A. 가장 쉬운 길 — 명령어로 설치 (`uv tool install`)
프로젝트 폴더·가상환경을 신경 쓰지 않고 어디서나 `markitdown` 명령을 쓰게 한다.
```powershell
uv tool install "markitdown[all]"
uv tool install markitdown-mcp
markitdown --version
```
`... is not on your PATH` 경고가 나오면 `uv tool update-shell` 을 실행하고 창을 다시 연다.
업데이트: `uv tool upgrade markitdown` / 지우기: `uv tool uninstall markitdown`.

설치 없이 한 번만: `uvx --from "markitdown[all]" markitdown "파일.pdf"`

## B. 프로젝트 폴더에 가상환경 (`uv venv`) — 코드와 함께 쓸 때
```powershell
mkdir C:\work\md-lab
cd C:\work\md-lab
uv venv --python 3.13
.\.venv\Scripts\Activate.ps1
uv pip install "markitdown[all]"
markitdown --version
```
- 가상환경 안에서는 `pip` 이 아니라 **`uv pip`** 을 쓴다.
- 활성화하지 않고 실행하려면: `uv run markitdown "파일.pdf"` (현재 폴더의 .venv를 쓴다).
- 나중에 다시 쓸 때는 폴더로 가서 `.\.venv\Scripts\Activate.ps1` 만 다시 실행.

## 자주 나는 오류
| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `PdfConverter ... MissingDependencyException` | `markitdown` 만 설치(선택 패키지 없음) | `uv pip install "markitdown[all]"` (또는 `[pdf,docx,pptx,xlsx]`) |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | PowerShell 실행 정책 | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` 후 다시, 또는 활성화 없이 `uv run markitdown ...` |
| `unrecognized arguments: 자료 2026.pdf` | 파일명 띄어쓰기 | 경로 전체를 큰따옴표로: `"회의 자료 2026.pdf"` |
| `markitdown : The term 'markitdown' is not recognized` | 가상환경을 안 켰거나 PATH 미반영 | `.\.venv\Scripts\Activate.ps1` 또는 `uv tool update-shell` 후 창 다시 열기 |
| 대괄호 때문에 설치 오류 | 셸이 `[ ]` 를 해석 | `"markitdown[all]"` 처럼 따옴표로 감싼다 |
| `uv venv --python 3.12` 가 내려받기 뒤 실패 | 회사 PC 보안 정책이 uv의 파이썬 링크 만들기를 막는 경우 | 이미 설치된 파이썬 버전으로: `uv venv --python 3.13` (3.10~3.14 아무거나) |

## 변환 명령 모음
```powershell
markitdown "원본\보고서.pdf" -o "결과\보고서.pdf.md"     # 파일로 저장
markitdown "원본\보고서.docx" > "결과\보고서.docx.md"     # 리다이렉션(인코딩이 깨지면 -o 를 쓴다)
markitdown --list-plugins                                  # 설치된 플러그인 보기(ocr 등)
```
