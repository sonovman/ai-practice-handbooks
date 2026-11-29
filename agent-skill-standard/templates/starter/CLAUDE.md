@AGENTS.md

- Claude Code의 프로젝트 스킬은 `.claude/skills/`에서 읽힌다. 원본은 `.agents/skills/`에 두고 `python tools/agentkit.py sync --source .agents/skills --target .claude/skills --apply`로 맞춘다.
- 작업대 사용량은 `/context`로 본다. 주제가 바뀌면 `/clear`.
