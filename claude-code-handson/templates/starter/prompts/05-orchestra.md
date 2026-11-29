# 05 오케스트라 — Claude Code가 지휘하고 다른 에이전트가 검수

## A. Claude Code 안에서(서브에이전트·에이전트 팀)
"계산기에 곱하기·거듭제곱을 추가해 줘. 구현은 네가 하고, 끝나면 reviewer 에이전트에게 검수를 맡겨
표로 받은 뒤 내가 고를 수 있게 보여 줘."

(에이전트 팀을 켰다면) "팀원 3명을 만들어 줘: 구현(calc.py만), 시험(tests/만), 검수(reviewer 유형, 수정 금지).
서로 같은 파일을 고치지 않게 나눠 줘."

## B. 다른 회사 에이전트에게 검수 맡기기(설치·로그인돼 있을 때)
"방금 바꾼 내용을 git diff로 뽑아 work/diff.txt에 저장하고, 아래 명령으로 다른 에이전트의 의견을 받아
work/review-*.md에 저장해 줘. 그들은 파일을 고치지 않는다. 의견을 합쳐 표로 보여 주고, 반영은 내가 고른 것만."
  - Codex(ChatGPT 계정): codex exec "work/diff.txt를 검수해. 고치지 말고 문제·위치·제안만 표로."
  - Gemini CLI(Google 계정): gemini -p "work/diff.txt를 검수해. 고치지 말고 문제·위치·제안만 표로."
  - GitHub Copilot CLI: copilot -p "work/diff.txt를 검수해. 고치지 말고 문제·위치·제안만 표로."
  (각 명령의 비대화 옵션 이름은 판에 따라 다르니 `--help`로 확인)

## C. Orca로 여러 책상(워크트리)에서
Orca에서 작업마다 워크트리를 만들고, 한 칸에는 Claude Code(구현), 다른 칸에는 Codex·Gemini(검수)를 띄운다.
합치기(merge)와 최종 판단은 사람이 한다. 자세한 설치는 핸드북 38편.
