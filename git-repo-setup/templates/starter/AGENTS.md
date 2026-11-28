# AGENTS.md — 로컬 Git 저장소 구축·연동 작업 규칙 (항상 적용)

이 작업 폴더에서 Git·GitHub 관련 요청을 받으면 아래 규칙을 따른다.

## 1. 먼저 진단, 그다음 명령
- 저장소를 만들거나 연결하기 전에 `python tools/repo_doctor.py <경로>`로 현재 상태를 확인한다.
  (일반 폴더인지, 진짜 저장소 루트는 어디인지, origin·추적 관계·최초 커밋·중복 폴더·민감 파일)
- 상황을 다섯 가지 중 하나로 분류한다: 새로 만들기(new) · 기존 폴더 전환(existing) ·
  기존 저장소 연결(connect) · 복제(clone) · 설정 확인(inspect).
- 명령은 `python tools/make_commands.py <상황> ...`으로 만들고, **한 줄씩** 실행하며 결과를 확인한다.
  오류가 나면 다음 줄로 넘어가지 않는다.

## 1-1. .gitignore 먼저 (여러 PC 공통)
- 작업을 시작하거나 다른 PC에서 저장소를 열면 `python tools/gitignore_check.py --fetch`로 확인한다.
- 결과의 권장 조치를 따른다: **GitHub에 이미 있으면 새로 만들지 말고 `git pull --ff-only`**,
  어디에도 없으면 사용자와 대화하며 `--create`로 만든 뒤 커밋·푸시, 필수 규칙이 빠졌으면 `--merge`.
- `.gitignore`는 저장소에 커밋해 올린다. 그래야 다른 PC도 pull로 같은 규칙을 받는다.

## 2. 바꾸기 전에 사람 승인
- `git init`, `git remote add/set-url/remove`, `git push`, 폴더 이동·삭제처럼 저장소를 바꾸는 동작은
  무엇을 할지 먼저 설명하고 사용자 승인을 받은 뒤 실행한다.
- `git push --force`, `git reset --hard`, 이력 재작성은 사용자가 명시적으로 요청할 때만, 백업 후에 한다.

## 3. 원칙
- GitHub에 이미 있는 저장소는 `clone`한다(같은 폴더에 init + remote add로 다시 만들지 않는다).
- 로컬에 커밋이 있으면 GitHub 저장소는 README·.gitignore·라이선스 없이 **빈 저장소**로 만든다.
- 처음 공개 범위는 **Private**을 기본으로 묻는다.
- `git add .` 전에 `.gitignore`와 민감 파일(.env·키·고객자료·미공개 발명)을 확인한다.
- 원격 주소에 토큰·비밀번호를 넣지 않는다(`https://토큰@github.com/...` 금지). 인증은 Git Credential Manager·GitHub Desktop 로그인·SSH 키로 한다.
- 비밀값은 출력할 때 가린다(`ghp_…XYZ`).
- 개인이 운영하는 중계 서버를 거치지 않는다. 공식 GitHub·GitHub Desktop·로컬 git만 쓴다.

## 4. 보고
- 끝나면 저장소 루트 경로, origin 주소, 현재 브랜치와 추적 관계(`git branch -vv`)를 한 줄씩 알려 준다.
