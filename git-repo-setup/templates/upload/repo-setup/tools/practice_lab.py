#!/usr/bin/env python3
"""practice_lab.py — GitHub 없이 연습하는 로컬 실습장 (표준 라이브러리 + git)

임시 폴더 안에 '가짜 GitHub'(bare 저장소)와 'PC1·PC2' 폴더를 만들어,
새 저장소 → 연결 → 최초 push → 다른 PC에서 clone → pull 흐름과
자주 만나는 오류 6가지를 실제로 일으켜 보고 출력 그대로 기록합니다.
내 GitHub 계정·실제 저장소·전역 설정은 건드리지 않습니다(전용 임시 설정 사용).

사용:
  python tools/practice_lab.py                       # 화면에 출력
  python tools/practice_lab.py --out work/lab.txt    # 파일로 저장
  python tools/practice_lab.py --keep                # 실습 폴더를 지우지 않고 남김
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile


class Lab:
    def __init__(self, root):
        self.root = root
        self.log = []
        cfg = os.path.join(root, "lab.gitconfig")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write("[user]\n\tname = Alex Morgan\n\temail = alex@example.com\n"
                    "[init]\n\tdefaultBranch = main\n[advice]\n\tdetachedHead = false\n"
                    "[core]\n\tautocrlf = false\n")
        self.env = dict(os.environ)
        self.env.update({"GIT_CONFIG_GLOBAL": cfg, "GIT_CONFIG_NOSYSTEM": "1",
                         "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C", "LANG": "C"})
        self.env.pop("GIT_DIR", None)

    def show(self, text):
        return text.replace(self.root, "LAB").replace("\\", "/")

    def title(self, text):
        self.log.append("")
        self.log.append("=" * 64)
        self.log.append(text)
        self.log.append("=" * 64)

    def note(self, text):
        self.log.append("  ※ " + text)

    def git(self, args, cwd, expect_fail=False):
        p = subprocess.run(["git"] + args, cwd=cwd, env=self.env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        where = self.show(cwd)
        shown = " ".join('"%s"' % a if " " in a else a for a in args)
        self.log.append(f"[{where}] $ git " + self.show(shown))
        out = (p.stdout + p.stderr).strip()
        for line in out.splitlines():
            self.log.append("    " + self.show(line))
        if expect_fail and p.returncode == 0:
            raise RuntimeError("실패를 기대했지만 성공함: git " + " ".join(args))
        if not expect_fail and p.returncode != 0:
            raise RuntimeError("명령 실패: git " + " ".join(args) + "\n" + out)
        return p

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        self.log.append(f"[{self.show(os.path.dirname(path))}] (편집기로 저장) {os.path.basename(path)}")

    def mkdir(self, path):
        os.makedirs(path, exist_ok=True)
        return path


def run(root):
    L = Lab(root)
    gh = L.mkdir(os.path.join(root, "github", "example-developer"))
    pc1 = L.mkdir(os.path.join(root, "pc1", "GitProjects"))
    pc2 = L.mkdir(os.path.join(root, "pc2", "Development"))
    origin = os.path.join(gh, "sample-project.git")

    L.title("실습 1. 새 로컬 저장소 → 빈 원격 저장소에 연결 → 최초 push")
    L.git(["init", "--bare", "-b", "main", origin], gh)
    L.note("위 줄은 GitHub에서 '빈 저장소'를 만든 것과 같습니다(README 없이).")
    proj = L.mkdir(os.path.join(pc1, "sample-project"))
    L.git(["init", "-b", "main"], proj)
    L.write(os.path.join(proj, "README.md"), "# Sample Project\n")
    L.git(["status", "--short"], proj)
    L.git(["add", "README.md"], proj)
    L.git(["commit", "-m", "Initial commit"], proj)
    L.git(["remote", "add", "origin", origin], proj)
    L.git(["remote", "-v"], proj)
    L.note("주소를 등록했을 뿐 아직 아무것도 전송되지 않았습니다.")
    L.git(["push", "-u", "origin", "main"], proj)
    L.git(["branch", "-vv"], proj)
    L.note("-u 덕분에 main 이 origin/main 을 추적합니다. 이제 git push / git pull 만으로 됩니다.")

    L.title("실습 2. 다른 PC에서 clone → 수정·push → 첫 PC에서 pull")
    L.git(["clone", origin, "sample-project"], pc2)
    proj2 = os.path.join(pc2, "sample-project")
    L.git(["remote", "-v"], proj2)
    L.note("clone은 origin 등록과 추적 관계까지 자동으로 해 줍니다(init·remote add 불필요).")
    L.write(os.path.join(proj2, "notes.md"), "home PC note\n")
    L.git(["add", "notes.md"], proj2)
    L.git(["commit", "-m", "Add notes from home PC"], proj2)
    L.git(["push"], proj2)
    L.git(["fetch"], proj)
    L.git(["status", "-sb"], proj)
    L.note("fetch는 원격 이력만 가져오고 내 파일은 그대로입니다. behind 1 = 받을 커밋 1개.")
    L.git(["pull", "--ff-only"], proj)
    L.git(["log", "--oneline"], proj)

    L.title("오류 1. fatal: not a git repository")
    plain = L.mkdir(os.path.join(pc1, "plain-folder"))
    L.git(["status"], plain, expect_fail=True)
    L.note("저장소 폴더로 이동하지 않았거나, 아직 git init 하지 않은 일반 폴더입니다.")

    L.title("오류 2. remote origin already exists")
    L.git(["remote", "add", "origin", origin], proj, expect_fail=True)
    L.git(["remote", "get-url", "origin"], proj)
    L.note("주소를 바꿀 때만 git remote set-url origin <새 주소>.")

    L.title("오류 3. src refspec main does not match any (커밋 없이 push)")
    empty_remote = os.path.join(gh, "empty-project.git")
    L.git(["init", "--bare", "-b", "main", empty_remote], gh)
    nocommit = L.mkdir(os.path.join(pc1, "empty-project"))
    L.git(["init", "-b", "main"], nocommit)
    L.git(["remote", "add", "origin", empty_remote], nocommit)
    L.git(["push", "-u", "origin", "main"], nocommit, expect_fail=True)
    L.write(os.path.join(nocommit, "README.md"), "# Empty Project\n")
    L.git(["add", "."], nocommit)
    L.git(["commit", "-m", "Initial commit"], nocommit)
    L.git(["push", "-u", "origin", "main"], nocommit)
    L.note("최초 커밋을 만든 뒤에는 정상적으로 올라갑니다.")

    L.title("오류 4. rejected (fetch first / non-fast-forward) — 두 PC가 따로 고친 경우")
    L.write(os.path.join(proj2, "home.md"), "edited at home\n")
    L.git(["add", "."], proj2)
    L.git(["commit", "-m", "Edit at home"], proj2)
    L.git(["push"], proj2)
    L.write(os.path.join(proj, "office.md"), "edited at office\n")
    L.git(["add", "."], proj)
    L.git(["commit", "-m", "Edit at office"], proj)
    L.git(["push"], proj, expect_fail=True)
    L.git(["pull", "--ff-only"], proj, expect_fail=True)
    L.note("--ff-only는 이력이 갈라지면 멈춥니다(의도치 않은 병합 방지).")
    L.git(["log", "--oneline", "--graph", "--all"], proj)
    L.git(["pull", "--no-rebase", "--no-edit"], proj)
    L.git(["push"], proj)
    L.note("서로 다른 파일을 고쳤으므로 merge로 깔끔하게 합쳐졌습니다. 강제 푸시(--force)는 쓰지 않습니다.")

    L.title("오류 5. GitHub에서 README를 만들어 둔 저장소에 로컬 저장소를 연결한 경우")
    readme_remote = os.path.join(gh, "readme-first.git")
    L.git(["init", "--bare", "-b", "main", readme_remote], gh)
    seed = L.mkdir(os.path.join(root, "github-web-seed"))
    L.git(["clone", readme_remote, "w"], seed)
    w = os.path.join(seed, "w")
    L.write(os.path.join(w, "README.md"), "# readme-first (created on GitHub web)\n")
    L.git(["add", "."], w)
    L.git(["commit", "-m", "Initial commit"], w)
    L.git(["push", "-u", "origin", "main"], w)
    L.note("위 4줄은 GitHub 웹에서 'Add README'를 켠 것과 같습니다.")
    loc = L.mkdir(os.path.join(pc1, "readme-first"))
    L.git(["init", "-b", "main"], loc)
    L.write(os.path.join(loc, "main.py"), "print('hello')\n")
    L.git(["add", "."], loc)
    L.git(["commit", "-m", "Initial commit"], loc)
    L.git(["remote", "add", "origin", readme_remote], loc)
    L.git(["push", "-u", "origin", "main"], loc, expect_fail=True)
    L.git(["pull", "origin", "main", "--no-rebase"], loc, expect_fail=True)
    L.note("서로 무관한 최초 커밋 두 개 → 'unrelated histories'. 처음부터 빈 저장소로 만들면 생기지 않습니다.")
    L.git(["pull", "origin", "main", "--no-rebase", "--allow-unrelated-histories", "--no-edit"], loc)
    L.git(["push", "-u", "origin", "main"], loc)
    L.note("이미 생겼다면 내용을 확인한 뒤 --allow-unrelated-histories 로 한 번 합칩니다.")

    L.title("오류 6. 중복 폴더 — 바깥 폴더를 고쳐도 Git이 모른다")
    dup_out = L.mkdir(os.path.join(pc1, "web-handbook"))
    L.git(["clone", origin, "web-handbook"], dup_out)
    L.write(os.path.join(dup_out, "README.md"), "outer copy - not tracked\n")
    L.git(["status", "--short"], os.path.join(dup_out, "web-handbook"))
    L.note("바깥 web-handbook/README.md를 고쳤지만 안쪽 저장소의 status는 비어 있습니다.")
    L.git(["rev-parse", "--show-toplevel"], os.path.join(dup_out, "web-handbook"))
    L.git(["status"], dup_out, expect_fail=True)

    L.title("덧붙임. .gitignore와 이미 추적 중인 파일")
    L.write(os.path.join(proj, ".env"), "API_KEY=FAKE-not-a-real-key\n")
    L.git(["add", ".env"], proj)
    L.git(["commit", "-m", "Oops: add env"], proj)
    L.write(os.path.join(proj, ".gitignore"), ".env\n")
    L.git(["status", "--short"], proj)
    L.note(".gitignore에 넣어도 이미 추적 중인 .env 는 계속 추적됩니다.")
    L.git(["rm", "--cached", ".env"], proj)
    L.git(["add", ".gitignore"], proj)
    L.git(["commit", "-m", "Stop tracking .env"], proj)
    L.git(["log", "--oneline", "-3", "--", ".env"], proj)
    L.note("로컬 파일은 남고 추적만 멈춥니다. 과거 커밋에는 남으므로 진짜 키였다면 폐기·재발급(22편 8장).")
    return L.log


def main(argv=None):
    ap = argparse.ArgumentParser(description="GitHub 없이 연습하는 로컬 실습장")
    ap.add_argument("--out", help="기록 저장 경로")
    ap.add_argument("--keep", action="store_true", help="실습 폴더를 남김")
    a = ap.parse_args(argv)
    if shutil.which("git") is None:
        print("Git이 설치되어 있지 않습니다.", file=sys.stderr)
        return 2
    root = tempfile.mkdtemp(prefix="gitlab-")
    try:
        log = run(root)
    finally:
        if not a.keep:
            shutil.rmtree(root, ignore_errors=True)
    text = "\n".join(log).strip() + "\n"
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"기록 저장: {a.out}")
    else:
        print(text)
    if a.keep:
        print(f"실습 폴더: {root}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
