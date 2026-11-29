@AGENTS.md

# Claude Code 전용 메모 (짧게 유지 — 200줄 안쪽)
- 비밀 파일 차단은 이 파일이 아니라 `.claude/settings.json`의 `permissions.deny`가 강제한다. 여기 적은 말은 부탁일 뿐이다.
- 끝내기 전 시험은 Stop 훅(`.claude/hooks/stop_check.py`)이 자동으로 돌린다. 실패 메시지를 받으면 원인을 고친 뒤 다시 끝낸다.
- 작업대 사용량은 `/context`, 주제가 바뀌면 사용자에게 `/clear`를 권한다.
- 문서 변환은 `md-office` 스킬, 주간 보고서는 `weekly-report` 스킬을 쓴다.
