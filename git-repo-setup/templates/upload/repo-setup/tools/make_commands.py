#!/usr/bin/env python3
"""make_commands.py — 상황별 Git 명령어 생성기 (표준 라이브러리만)

상황(새로 만들기/기존 폴더 전환/기존 저장소 연결/복제/설정 확인)과 경로·계정·저장소
이름을 넣으면, 한 줄씩 실행할 명령어를 만들어 줍니다. 명령을 실행하지는 않습니다.

사용:
  python tools/make_commands.py new --path D:\\GitProjects\\sample-project --owner example-developer --repo sample-project
  python tools/make_commands.py clone --path D:\\GitProjects\\web-handbook --owner example-developer --repo web-handbook
  python tools/make_commands.py existing --path D:\\Work\\research-tool --owner example-developer --repo research-tool --protocol ssh
  python tools/make_commands.py inspect --path D:\\GitProjects\\sample-project --shell bash
상황: new | existing | connect | clone | inspect
"""
import argparse
import ntpath
import posixpath
import re
import sys

SCENARIOS = {
    "new": "새 폴더에 저장소를 만들고 GitHub에 연결",
    "existing": "기존 일반 폴더를 저장소로 전환하고 연결",
    "connect": "이미 Git 저장소인 폴더를 GitHub에 연결",
    "clone": "GitHub에 있는 저장소를 내 PC로 복제",
    "inspect": "현재 저장소 설정 확인(바꾸지 않음)",
}

OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
BAD_BRANCH = re.compile(r"(\s|\.\.|[~^:?*\[\\]|@\{|^-|^/|/$|\.lock$|\.$|//)")


class InputError(ValueError):
    pass


def validate(owner, repo, branch, path, need_remote=True):
    if not path or not path.strip():
        raise InputError("경로(--path)를 입력하세요.")
    if need_remote:
        if not OWNER_RE.match(owner or ""):
            raise InputError("GitHub 계정 이름은 영문·숫자·하이픈(-)만, 39자 이내이며 하이픈으로 시작·끝날 수 없습니다.")
        if not REPO_RE.match(repo or "") or repo in (".", ".."):
            raise InputError("저장소 이름은 영문·숫자와 . _ - 만 쓸 수 있습니다.")
        if repo.lower().endswith(".git"):
            raise InputError("저장소 이름에 .git 은 붙이지 마세요(주소에서 자동으로 붙습니다).")
    if not branch or BAD_BRANCH.search(branch):
        raise InputError("브랜치 이름이 올바르지 않습니다(공백·..·~^:?*[\\ 사용 불가).")


def remote_url(owner, repo, protocol):
    if protocol == "ssh":
        return f"git@github.com:{owner}/{repo}.git"
    return f"https://github.com/{owner}/{repo}.git"


def q(value, shell):
    """셸에 맞게 작은따옴표로 감싼다."""
    if shell == "powershell":
        return "'" + value.replace("'", "''") + "'"
    return "'" + value.replace("'", "'\\''") + "'"


def build(scenario, path, owner="", repo="", branch="main", protocol="https", shell="powershell"):
    if scenario not in SCENARIOS:
        raise InputError("상황은 new, existing, connect, clone, inspect 중 하나입니다.")
    if shell not in ("powershell", "bash"):
        raise InputError("셸은 powershell 또는 bash 입니다.")
    if protocol not in ("https", "ssh"):
        raise InputError("연결 방식은 https 또는 ssh 입니다.")
    validate(owner, repo, branch, path, need_remote=scenario != "inspect")
    ps = shell == "powershell"
    P = q(path, shell)
    B = q(branch, shell)
    url = remote_url(owner, repo, protocol) if scenario != "inspect" else ""
    U = q(url, shell) if url else ""
    cd = (f"Set-Location -LiteralPath {P}" if ps else f"cd {P}")
    lines = []

    def c(text):
        lines.append("# " + text)

    if scenario == "new":
        c("전제: GitHub에 README·.gitignore·라이선스 없이 '빈' 저장소를 먼저 만들어 둡니다.")
        lines.append(f"New-Item -ItemType Directory -Force -Path {P}" if ps else f"mkdir -p {P}")
        lines.append(cd)
        lines.append(f"git init -b {B}")
        title = " ".join(w[:1].upper() + w[1:].lower() for w in repo.replace("-", " ").replace("_", " ").split()) or "Project"
        readme = q("# " + title, shell)
        if ps:
            lines.append(f"Set-Content -Path README.md -Value {readme} -Encoding utf8")
        else:
            lines.append(f"printf '%s\\n' {readme} > README.md")
        lines.append("git status")
        lines.append("git add .")
        lines.append(f"git commit -m {q('Initial commit', shell)}")
        lines.append(f"git remote add origin {U}")
        lines.append("git remote -v")
        lines.append(f"git push -u origin {B}")
    elif scenario == "existing":
        c("전제: GitHub에 빈 저장소를 만들고, 민감 파일(.env·키·고객자료)을 .gitignore로 먼저 제외합니다.")
        lines.append(cd)
        lines.append("git rev-parse --is-inside-work-tree   # 'true'가 나오면 이미 저장소 → 'connect'를 쓰세요")
        lines.append(f"git init -b {B}")
        lines.append("git status")
        c("올라갈 목록을 확인한 뒤 진행합니다.")
        lines.append("git add .")
        lines.append("git diff --cached --stat")
        lines.append(f"git commit -m {q('Initial commit', shell)}")
        lines.append(f"git remote add origin {U}")
        lines.append(f"git push -u origin {B}")
    elif scenario == "connect":
        c("전제: 커밋이 1개 이상 있고, origin이 아직 없으며, GitHub 저장소는 비어 있습니다.")
        lines.append(cd)
        lines.append("git status")
        lines.append("git log --oneline -1")
        lines.append("git remote -v   # 이미 origin이 보이면 add 대신 set-url")
        lines.append(f"git branch -M {B}")
        lines.append(f"git remote add origin {U}")
        lines.append(f"git push -u origin {B}")
    elif scenario == "clone":
        parent = (ntpath if ps else posixpath).dirname(path.rstrip("\\/")) or "."
        c("전제: 대상 폴더가 없거나 비어 있어야 합니다. init·remote add는 필요 없습니다.")
        lines.append(f"Set-Location -LiteralPath {q(parent, shell)}" if ps else f"cd {q(parent, shell)}")
        lines.append(f"git clone {U} {P}")
        lines.append(cd)
        lines.append("git remote -v")
        lines.append("git branch -vv")
    elif scenario == "inspect":
        lines.append(cd)
        lines.append("git rev-parse --show-toplevel")
        lines.append("git status")
        lines.append("git branch -vv")
        lines.append("git remote -v")
        lines.append("git config --list --show-origin")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description="상황별 Git 명령어 생성기")
    ap.add_argument("scenario", choices=list(SCENARIOS))
    ap.add_argument("--path", required=True, help="로컬 저장소의 최종 경로")
    ap.add_argument("--owner", default="", help="GitHub 계정 또는 조직")
    ap.add_argument("--repo", default="", help="GitHub 저장소 이름")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--protocol", choices=["https", "ssh"], default="https")
    ap.add_argument("--shell", choices=["powershell", "bash"], default="powershell")
    a = ap.parse_args(argv)
    try:
        lines = build(a.scenario, a.path, a.owner, a.repo, a.branch, a.protocol, a.shell)
    except InputError as e:
        print("입력 오류: " + str(e), file=sys.stderr)
        return 2
    print("# " + SCENARIOS[a.scenario])
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
