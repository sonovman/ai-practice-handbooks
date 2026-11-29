# 00 설치·첫 실행 (터미널에 붙여 넣는 명령)

## Windows PowerShell (프롬프트가 PS C:\ 로 시작)
irm https://claude.ai/install.ps1 | iex

## Windows CMD (프롬프트가 C:\ 로 시작)
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd

## macOS · Linux · WSL
curl -fsSL https://claude.ai/install.sh | bash

## 확인 (새 터미널 창에서)
claude --version
claude doctor

## 작업 폴더 만들고 시작
mkdir study-cc
cd study-cc
claude

(첫 실행에 브라우저 로그인. Pro·Max·Team·Enterprise 또는 Console 계정 필요)
(Windows는 Git for Windows 설치 권장 — 없으면 PowerShell로 명령을 실행)
