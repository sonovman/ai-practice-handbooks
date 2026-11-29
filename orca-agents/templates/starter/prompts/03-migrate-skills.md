# 03. 기존 스킬 가져오기 — 전역 → 이 프로젝트(격리)

`python tools/skillkit.py list`로 Claude(~/.claude/skills)·Codex(~/.codex/skills)·공용(~/.agents/skills)·Antigravity 쪽 스킬을 모두 보여 줘.
그중 내가 고른 스킬만 `python tools/skillkit.py import <경로>`로 이 프로젝트 .agents/skills에 가져오고,
`python tools/skillkit.py lint`로 검사한 뒤 `python tools/skillkit.py sync`로 Claude Code용 사본을 맞춰 줘.
같은 이름이 전역과 프로젝트에 둘 다 있으면 알려 주고, 전역 쪽을 지울지는 내가 정할게.
