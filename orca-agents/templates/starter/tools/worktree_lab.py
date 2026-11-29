#!/usr/bin/env python3
"""worktree_lab.py — Orca 워크트리 원리를 실제 git으로 확인하는 실습장 (표준 라이브러리 + git)

임시 폴더에서 다음을 차례로 실행하고 출력을 그대로 기록합니다. 내 저장소·전역 설정은 건드리지 않습니다.
  1) 커밋이 하나도 없는 저장소에서 워크트리를 만들면? (기준점 없음)
  2) 최초 커밋 → 워크트리 2개(design-1, design-2) 만들기 — HEAD·브랜치는 각자, .git은 하나
  3) 한 폴더에서 두 에이전트가 같은 파일을 고치면? (마지막에 쓴 쪽만 남음)
  4) 워크트리에서는 각자 고쳐도 서로 영향 없음
  5) .gitignore된 .env는 새 워크트리에 없다 (→ .worktreeinclude가 필요한 이유)
  6) 고른 쪽(design-2)을 main에 합치고 나머지 워크트리 정리

사용:
  python tools/worktree_lab.py                     # 화면 출력
  python tools/worktree_lab.py --out work/lab.txt  # 파일 저장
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
            f.write("[user]\n\tname = Lab\n\temail = lab@example.com\n[init]\n\tdefaultBranch = main\n"
                    "[core]\n\tautocrlf = false\n[advice]\n\tdetachedHead = false\n")
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=cfg, GIT_CONFIG_NOSYSTEM="1",
                        LC_ALL="C", LANG="C", GIT_TERMINAL_PROMPT="0")

    def show(self, s):
        return s.replace(self.root, "LAB").replace("\\", "/")

    def title(self, t):
        self.log += ["", "=" * 64, t, "=" * 64]

    def note(self, t):
        self.log.append("  ※ " + t)

    def git(self, args, cwd, ok=True):
        p = subprocess.run(["git"] + args, cwd=cwd, env=self.env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        shown = " ".join('"%s"' % a if " " in a else a for a in args)
        self.log.append(f"[{self.show(cwd)}] $ git {self.show(shown)}")
        for line in (p.stdout + p.stderr).strip().splitlines():
            self.log.append("    " + self.show(line))
        if ok and p.returncode != 0:
            raise RuntimeError("git " + " ".join(args) + " 실패: " + p.stderr)
        return p

    def write(self, path, text, who="편집"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        preview = text.strip().replace("\n", " / ")[:60]
        self.log.append(f"[{self.show(os.path.dirname(path))}] ({who}) {os.path.basename(path)} ← {preview}")

    def cat(self, path):
        with open(path, encoding="utf-8") as f:
            text = f.read().strip()
        self.log.append(f"[{self.show(os.path.dirname(path))}] (내용 확인) {os.path.basename(path)}: {text}")
        return text


def run(root):
    L = Lab(root)
    proj = os.path.join(root, "landing")
    os.makedirs(proj)

    L.title("1. 커밋이 없는 저장소에서 워크트리 만들기 — 기준점(사진)이 없다")
    L.git(["init", "-b", "main"], proj)
    p = L.git(["worktree", "add", os.path.join(root, "landing-try"), "-b", "try"], proj, ok=False)
    if p.returncode == 0:
        L.git(["-C", os.path.join(root, "landing-try"), "log", "--oneline"], proj, ok=False)
        L.note("최신 git은 '--orphan'(아무 이력 없는 빈 브랜치)으로 만들어 버립니다. main과 출발점을 공유하지 않아 나중에 합치기 어렵습니다.")
        L.git(["worktree", "remove", "--force", os.path.join(root, "landing-try")], proj, ok=False)
    else:
        L.note("예전 git은 기준이 될 브랜치가 없어 바로 실패합니다.")
    L.note("Orca도 기준 브랜치(base ref)가 있어야 워크트리를 만듭니다 → 먼저 최초 커밋.")

    L.title("2. 최초 커밋 → 워크트리 2개 만들기")
    L.write(os.path.join(proj, "index.html"), "<h1>Landing</h1><p>기본 레이아웃</p>\n")
    L.write(os.path.join(proj, ".gitignore"), ".env\nnode_modules/\n")
    L.write(os.path.join(proj, ".env"), "API_KEY=FAKE-local-only\n")
    L.git(["add", "index.html", ".gitignore"], proj)
    L.git(["commit", "-m", "initial commit"], proj)
    d1 = os.path.join(root, "worktrees", "design-1")
    d2 = os.path.join(root, "worktrees", "design-2")
    L.git(["worktree", "add", d1, "-b", "design-1"], proj)
    L.git(["worktree", "add", d2, "-b", "design-2"], proj)
    L.git(["worktree", "list"], proj)
    L.git(["rev-parse", "--abbrev-ref", "HEAD"], d1)
    L.git(["rev-parse", "--abbrev-ref", "HEAD"], d2)
    L.git(["rev-parse", "--git-common-dir"], d1)
    L.note("폴더(책상)와 HEAD·브랜치는 각자, 이력 저장소(.git)는 원본 하나를 함께 씁니다.")

    L.title("3. 한 폴더에서 두 에이전트가 같은 파일을 고치면")
    single = os.path.join(proj, "index.html")
    L.write(single, "<h1>Landing</h1><p>20대 감성: 네온·짧은 문구</p>\n", who="에이전트 A")
    L.write(single, "<h1>Landing</h1><p>50대 감성: 큰 글씨·차분한 색</p>\n", who="에이전트 B")
    L.cat(single)
    L.note("A가 쓴 내용은 흔적 없이 사라졌습니다(마지막에 쓴 쪽만 남음). 서로 알지도 못합니다.")
    L.git(["checkout", "--", "index.html"], proj)

    L.title("4. 워크트리에서는 각자 고쳐도 서로 영향 없음")
    L.write(os.path.join(d1, "index.html"), "<h1>Landing</h1><p>20대 감성: 네온·짧은 문구</p>\n", who="Claude @design-1")
    L.git(["commit", "-am", "20대 감성 디자인"], d1)
    L.write(os.path.join(d2, "index.html"), "<h1>Landing</h1><p>50대 감성: 큰 글씨·차분한 색</p>\n", who="Codex @design-2")
    L.git(["commit", "-am", "50대 감성 디자인"], d2)
    L.cat(os.path.join(proj, "index.html"))
    L.cat(os.path.join(d1, "index.html"))
    L.cat(os.path.join(d2, "index.html"))
    L.git(["log", "--oneline", "--graph", "--all"], proj)
    L.note("main은 그대로, 두 갈래가 각자의 책상에서 동시에 진행됐습니다.")

    L.title("5. .gitignore된 파일은 새 워크트리에 없다")
    L.log.append(f"[{L.show(proj)}] .env 있음? {os.path.exists(os.path.join(proj, '.env'))}")
    L.log.append(f"[{L.show(d1)}] .env 있음? {os.path.exists(os.path.join(d1, '.env'))}")
    L.note("워크트리는 '커밋된 것'만 새로 꺼냅니다. .env·node_modules 같은 제외 파일은 비어 있으므로"
           " Orca의 .worktreeinclude(복사)·orca.yaml sharedDirectories(공유)로 채웁니다.")

    L.title("6. 고른 쪽을 main에 합치고 정리")
    L.git(["merge", "--no-edit", "design-2"], proj)
    L.cat(os.path.join(proj, "index.html"))
    L.git(["worktree", "remove", d1], proj)
    L.git(["branch", "-D", "design-1"], proj)
    L.git(["worktree", "remove", d2], proj)
    L.git(["branch", "-d", "design-2"], proj)
    L.git(["worktree", "list"], proj)
    L.note("Orca 사이드바의 워크스페이스 삭제·정리도 결국 이 git 명령을 대신 실행합니다.")
    return L.log


def main(argv=None):
    ap = argparse.ArgumentParser(description="Orca 워크트리 원리 실습장")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if shutil.which("git") is None:
        print("Git이 설치되어 있지 않습니다.", file=sys.stderr)
        return 2
    root = tempfile.mkdtemp(prefix="wtlab-")
    try:
        log = run(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    text = "\n".join(log).strip() + "\n"
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print("기록 저장: " + a.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
