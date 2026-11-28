---
trigger: model_decision
description: Git 저장소를 만들거나(init·clone) 원격을 연결·변경(remote add/set-url/remove)하거나 push·pull할 때 적용한다.
---

# 저장소 구축·연동 안전 규칙

1. 실행 전 `python tools/repo_doctor.py <경로>`로 상태를 보고, 결과의 '실패'가 있으면 멈추고 알린다.
2. 지금 폴더가 **진짜 저장소 루트**인지 `git rev-parse --show-toplevel`로 확인한다. 바깥에 같은 이름 폴더가 있으면(중복 폴더) 어느 쪽에서 작업할지 사용자에게 묻는다.
3. GitHub에 저장소가 이미 있으면 clone, 없으면 빈 저장소를 만든 뒤 remote add → push -u.
4. `remote origin already exists`가 나오면 add를 반복하지 말고 `git remote -v`로 확인 후, 바꿀 때만 set-url.
5. push가 rejected 되면 `git fetch` → `git status` → `git log --oneline --graph --all`로 원인을 보고하고, 사용자에게 merge/rebase를 고르게 한다. 강제 푸시는 제안하지 않는다.
6. `refusing to merge unrelated histories`는 GitHub에서 README 등을 만들어 둔 경우다. 두 쪽 내용을 보여 주고 승인받은 뒤 `--allow-unrelated-histories`로 한 번만 합친다.
7. `git add .` 전에 `python tools/gitignore_check.py --fetch`로 .gitignore를 확인한다. GitHub에 이미 있으면 새로 만들지 않고 pull, 없으면 내용을 보여 주고 승인받아 만든 뒤 커밋·푸시한다.
8. 실시간 동기화 폴더(OneDrive·Dropbox·Google Drive·Synology Drive 등) 안의 저장소는 두 PC에서 동시에 열지 않도록 안내한다.
