# 05. claude.ai·ChatGPT에서 쓰던 스킬을 로컬로
(claude.ai는 같은 계정으로 로그인한 Claude Code에 ~/.claude/skills/synced 로 자동으로 내려옵니다 — 거기는 읽기 전용)
synced 폴더나 내려받은 ZIP의 <스킬이름>을 이 프로젝트에서 고쳐 쓰고 싶어.
`python tools/skill_shelf.py migrate <폴더 경로> --to project --project .` 로 미리보기 → 승인 후 --apply,
그다음 description을 이 프로젝트 용도에 맞게 다듬어 줘. 원본(클라우드)은 그대로 둬.
