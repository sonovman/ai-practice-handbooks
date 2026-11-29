# 01. 처음 세팅 — 이 폴더를 Orca 프로젝트로

(Orca에서 이 폴더를 프로젝트로 추가한 뒤, 메인 워크스페이스의 Claude 채팅에 붙여 넣기)
이 폴더를 Orca 특허분석 작업장으로 준비해 줘.
1) `git status`로 Git 저장소인지 보고, 아니면 `git init -b main` 후 지금 파일로 최초 커밋을 만들어 줘(inbox/는 제외됨).
2) `python tools/orca_preflight.py`를 실행해 결과를 쉽게 설명해 줘.
3) `python tools/skillkit.py sync`로 Claude Code용 스킬 사본을 만들어 줘.
4) `python tools/skillkit.py list`로 내 PC의 전역·프로젝트 스킬 목록을 보여 주고, 이 프로젝트에 가져올 만한 특허 관련 스킬을 추천해 줘(가져오기는 내가 고른 것만).
