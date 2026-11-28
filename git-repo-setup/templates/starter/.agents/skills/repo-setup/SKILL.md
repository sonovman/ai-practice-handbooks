---
name: repo-setup
description: 로컬 Git 저장소를 만들거나(새 폴더·기존 폴더·clone) GitHub 원격에 연결·변경하고, 경로·중복 폴더·push 거절 같은 문제를 진단해 한 줄씩 해결할 때 사용.
---

# 로컬 저장소 구축·연동 (repo-setup)

Windows PowerShell·GitHub Desktop 사용자를 기준으로, 상황을 먼저 가르고 명령을 한 줄씩 실행한다.

## 1. 진단
```
python tools/repo_doctor.py <경로>            # 읽기 전용
python tools/repo_doctor.py <경로> --report work/doctor.md
```
결과에서 확인할 것: 저장소 여부 · 루트 경로 · 최초 커밋 · origin · 추적(upstream) · 중복 폴더 · 민감 파일 · 동기화 폴더.

## 2. 상황 분류 → 명령 생성
| 지금 상태 | 상황 | 생성 |
|---|---|---|
| GitHub에 저장소가 있고 내 PC엔 없음 | clone | `make_commands.py clone --path ... --owner ... --repo ...` |
| 아무것도 없음 | new | `make_commands.py new ...` |
| 일반 폴더에 파일이 있음 | existing | `make_commands.py existing ...` |
| 이미 Git 저장소(커밋 있음), origin 없음 | connect | `make_commands.py connect ...` |
| 설정만 보고 싶음 | inspect | `make_commands.py inspect --path ...` |

SSH를 쓰면 `--protocol ssh`, macOS·Linux·Git Bash는 `--shell bash`.

## 2-1. .gitignore 확인·생성 (여러 PC 공통)
```
python tools/gitignore_check.py --fetch                  # 확인만
python tools/gitignore_check.py --create                 # 없으면 대화하며 만들기
python tools/gitignore_check.py --merge                  # 빠진 필수 규칙만 덧붙이기
python tools/gitignore_check.py --create --commit --push # 만들고 올리기
```
- 권장 조치가 "pull"이면 다른 PC가 이미 올린 것이다. 새로 만들지 말고 `git pull --ff-only`.
- 대화로 만들 때는 Python·Node·산출물·기밀 폴더 포함 여부와 추가 제외 항목을 묻고, 미리보기를 보여 준 뒤 승인받는다.
- 커밋 후 push해야 다른 PC가 받는다. 이미 추적 중인 파일은 `git rm --cached`가 필요하다고 알린다.

## 3. 실행 원칙
- 한 줄씩 실행하고 결과를 확인한다. 오류가 나면 멈추고 references/errors.md로 원인을 찾는다.
- 저장소를 바꾸는 명령(init, remote add/set-url/remove, push)은 사용자 승인 후 실행한다.
- GitHub 저장소는 빈 저장소로(README·.gitignore·라이선스 끔), 공개 범위는 Private을 먼저 묻는다.
- `git add .` 전에 gitignore_check.py로 .gitignore를, repo_doctor로 민감 파일을 확인한다.

## 4. 연습
실제 GitHub를 건드리기 전에 `python tools/practice_lab.py`로 가짜 원격에서 전 과정을 연습할 수 있다.

## 5. 보고
저장소 루트 · origin · `git branch -vv` 결과를 알려 준다. 비밀값은 가린다.
