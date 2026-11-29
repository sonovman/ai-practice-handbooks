# 01 설치와 첫 실행

## Windows (PowerShell) — Node.js 없이 설치하는 공식 스크립트
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"

## macOS · Linux
curl -fsSL https://chatgpt.com/codex/install.sh | sh

## (선택) npm — Node.js 22 이상이 있을 때만. 이름 앞의 @openai/ 를 꼭 붙인다
npm install -g @openai/codex

## 확인과 시작 (새 터미널 창에서)
codex --version
mkdir C:\dev\codex-study
cd C:\dev\codex-study
codex

첫 화면에서 "Sign in with ChatGPT" → 브라우저 로그인 → 폴더를 믿을지(trust) 확인 → Windows는 샌드박스 설정 안내를 따른다.
