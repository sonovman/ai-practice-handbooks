# 06 여러 세션 동시에 — 같은 파일을 둘이 고치지 않게

- 화면 나누기: Windows Terminal(Alt+Shift+D)이나 VS Code 터미널 분할로 왼쪽 codex, 오른쪽 claude(또는 두 번째 codex).
- 규칙: 고치는 쪽은 하나. 다른 세션은 검수·조사만 하거나, 다른 폴더(워크트리)에서 다른 일을 한다.
- 워크트리: "git worktree add ../game-sound sound 브랜치를 만들어 줘" → 두 번째 세션은 ../game-sound 에서.
- Orca: 작업마다 워크트리를 자동으로 나눠 여러 에이전트를 한 화면에(핸드북 38편).
- 비대화 검수: codex exec "git diff를 검수해. 고치지 말고 문제·위치·제안만 표로."
