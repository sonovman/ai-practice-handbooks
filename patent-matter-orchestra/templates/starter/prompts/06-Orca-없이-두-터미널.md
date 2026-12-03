# 06 Orca 없이 — Claude Code와 Codex를 터미널 두 개로
터미널 A(작성)에서 `claude`, 터미널 B(대조·공격)에서 `codex`를 같은 사건 폴더에서 연다.

터미널 A:
```
patent-matter-orchestra 스킬로 진행한다. 너는 작성 담당이다. tasks/T1.md를 수행하고, 끝나면 work/T1/에 결과를 쓰고 요약만 말해.
```
터미널 B:
```
patent-matter-orchestra 스킬로 진행한다. 너는 대조·공격 담당이다. tasks/T2.md를 수행해. work/T1/은 읽기만 하고 고치지 마.
```
그다음은 사람이 `python tools/matter_status.py`로 현황을 보고 관문 파일을 채운 뒤, A에는 T3·T6·T8a, B에는 T4·T5·T7·T8b를 차례로 맡긴다.
