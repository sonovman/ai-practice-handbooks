# 05. 터미널에서 공식 REST로 (파일 업로드 포함) — Claude Code·Codex·Antigravity·Gemini CLI 공용

이 폴더의 AGENTS.md를 따른다. 다음을 순서대로 해 줘.
1. inbox/sources.txt 를 source_gate.py로 점검하고 점검표를 보여 줘. [실패]가 있으면 멈추고 고칠 방법을 제안해.
2. 내가 "진행"이라고 하면 `python tools/gn_api.py create "<노트북 이름>"` 으로 노트북을 만들고 이름(notebooks/...)을 알려 줘.
3. `gn_api.py add ... --dry-run` 으로 보낼 요청을 먼저 보여 주고, 내가 확인하면 실제로 등록해.
4. work/result.md 로 결과 표를 저장하고 요약해 줘.

토큰은 gcloud가 주는 것을 쓰고, 화면·파일에 토큰 값을 출력하지 마.
