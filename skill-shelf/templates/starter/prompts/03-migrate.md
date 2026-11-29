# 03. Claude Code ↔ Codex·Antigravity 스킬 이사
~/.claude/skills 의 <스킬이름> 을 Codex에서도 쓰고 싶어.
`python tools/skill_shelf.py migrate ~/.claude/skills/<스킬이름> --to agents` 로 미리보기 → 승인 후 --apply.
Antigravity도 필요하면 --to gemini. 끝나면 새 대화에서 각 에이전트가 스킬을 보는지 확인하는 방법을 알려 줘.
