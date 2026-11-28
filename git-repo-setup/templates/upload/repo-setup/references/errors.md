# 자주 만나는 오류 (작성 환경에서 실제로 재현한 메시지)

| 메시지 | 원인 | 조치 |
|---|---|---|
| `fatal: not a git repository (or any of the parent directories): .git` | 저장소 폴더가 아니거나 상위 관리 폴더·중복 폴더의 바깥에서 실행 | 진짜 저장소 폴더로 이동(`git rev-parse --show-toplevel`). 새로 시작할 때만 `git init` |
| `error: remote origin already exists.` | origin이 이미 등록됨 | `git remote -v`로 확인 → 바꿀 때만 `git remote set-url origin <주소>` |
| `error: src refspec main does not match any` | 커밋이 없거나 브랜치 이름이 main이 아님 | `git add` → `git commit` 후 push. 이름이 다르면 `git branch -M main` |
| `! [rejected] main -> main (fetch first)` 또는 `(non-fast-forward)` | 원격에 내가 없는 커밋이 있음 | `git fetch` → `git status` → `git pull --ff-only`. 갈라졌으면 merge/rebase 선택. `--force` 금지 |
| `fatal: Not possible to fast-forward, aborting.` | `--ff-only`인데 이력이 갈라짐 | `git log --oneline --graph --all`로 확인 → `git pull --no-rebase`(merge) 또는 `git pull --rebase` |
| `fatal: refusing to merge unrelated histories` | GitHub에서 README 등을 만든 저장소에 별도로 만든 로컬 저장소를 연결 | 내용 확인 후 `git pull origin main --allow-unrelated-histories` 한 번. 다음부터는 빈 저장소로 생성 |
| `remote: Support for password authentication was removed` | GitHub 계정 비밀번호로 HTTPS 인증 시도 | Git Credential Manager(브라우저 로그인)·GitHub Desktop 로그인·토큰·SSH 키 사용 |
| `fatal: destination path '...' already exists and is not an empty directory.` | clone 대상 폴더가 비어 있지 않음 | 다른 경로를 지정하거나 빈 폴더로 |
| `error: The following untracked working tree files would be overwritten by merge: .gitignore` | 이 PC에서 만든 .gitignore가 GitHub에 이미 있는 .gitignore와 부딪힘 | 내 파일을 `.gitignore.mine`으로 이름 바꾸기 → `git pull --ff-only` → 필요한 줄만 옮기고 커밋·푸시. 예방: `gitignore_check.py --fetch`로 먼저 확인 |
