#!/usr/bin/env python3
"""repo_doctor.py — 로컬 Git 저장소 상태 진단 (표준 라이브러리만, 읽기 전용)

이 폴더가 Git 저장소인지, 진짜 저장소 루트는 어디인지, 원격(origin)·추적 관계·
최초 커밋·중복 폴더·민감 파일·동기화 폴더 위치를 한 번에 점검합니다.
아무것도 바꾸지 않습니다(네트워크도 쓰지 않음. --fetch를 줄 때만 git fetch 실행).

사용:
  python tools/repo_doctor.py                 # 현재 폴더
  python tools/repo_doctor.py D:\\GitProjects\\sample-project
  python tools/repo_doctor.py . --report work/doctor.md
  python tools/repo_doctor.py . --json
종료 코드: 0 이상 없음 · 1 경고 · 2 실패
"""
import argparse
import json
import os
import re
import subprocess
import sys

OK, INFO, WARN, FAIL = "OK", "INFO", "WARN", "FAIL"
LEVEL_RANK = {OK: 0, INFO: 0, WARN: 1, FAIL: 2}
LABEL = {OK: "정상", INFO: "참고", WARN: "경고", FAIL: "실패"}

SYNC_MARKERS = ["onedrive", "dropbox", "google drive", "googledrive", "my drive",
                "synologydrive", "synology drive", "icloud", "icloud drive", "box sync"]
SENSITIVE_PATTERNS = [r"^\.env$", r"^\.env\..+", r"\.pem$", r"\.key$", r"\.pfx$", r"\.p12$",
                      r"^credentials\.json$", r"^secrets?\.json$", r"^id_rsa$", r"^id_ed25519$"]
SENSITIVE_ALLOW = [r"\.example$", r"\.sample$", r"\.template$"]
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".idea", ".vscode"}


def run_git(args, cwd):
    """git 명령을 실행해 (코드, 표준출력) 반환. git이 없으면 (127, '')."""
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, ""
    return p.returncode, (p.stdout or "").strip()


def parse_version(text):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text or "")
    if not m:
        return None
    return tuple(int(x or 0) for x in m.groups())


def is_sensitive(name):
    if any(re.search(p, name, re.I) for p in SENSITIVE_ALLOW):
        return False
    return any(re.search(p, name, re.I) for p in SENSITIVE_PATTERNS)


def find_child_repos(path, depth=2):
    """path 아래(최대 depth 단계)에서 .git을 가진 폴더 목록."""
    found = []
    base_depth = path.rstrip(os.sep).count(os.sep)
    for root, dirs, _files in os.walk(path):
        if root.count(os.sep) - base_depth >= depth:
            dirs[:] = []
        if root != path and os.path.exists(os.path.join(root, ".git")):
            found.append(root)
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    return sorted(found)


def sync_marker(path):
    low = path.replace("\\", "/").lower()
    for m in SYNC_MARKERS:
        if m in low:
            return m
    return None


def url_has_credentials(url):
    return bool(re.match(r"^https?://[^/@\s]+@", url or ""))


def diagnose(path, do_fetch=False):
    """진단 결과 dict 반환. checks = [(level, 제목, 설명, 조치)]"""
    path = os.path.abspath(path)
    checks = []
    info = {"path": path}

    def add(level, title, detail="", fix=""):
        checks.append({"level": level, "title": title, "detail": detail, "fix": fix})

    if not os.path.isdir(path):
        add(FAIL, "폴더가 없습니다", path, "경로를 확인하세요.")
        return {"info": info, "checks": checks}

    code, ver = run_git(["--version"], path)
    if code == 127:
        add(FAIL, "Git이 설치되어 있지 않습니다", "", "Git for Windows를 설치한 뒤 새 PowerShell 창에서 git --version 을 확인하세요.")
        return {"info": info, "checks": checks}
    info["git_version"] = ver
    v = parse_version(ver)
    if v and v < (2, 28, 0):
        add(WARN, "Git 버전이 낮습니다", ver, "git init -b main 은 2.28 이상에서 됩니다. 최신 Git으로 업데이트하세요.")
    else:
        add(OK, "Git 설치 확인", ver)

    _c, uname = run_git(["config", "user.name"], path)
    _c, umail = run_git(["config", "user.email"], path)
    if uname and umail:
        add(OK, "커밋 작성자 설정", f"{uname} <{umail}>")
    else:
        add(WARN, "커밋 작성자(user.name / user.email)가 비어 있습니다", "",
            'git config --global user.name "이름" / git config --global user.email "GitHub에 등록한 이메일"')

    marker = sync_marker(path)
    if marker:
        add(WARN, "실시간 동기화 폴더 안에 있습니다", f"경로에 '{marker}' 포함",
            "같은 저장소를 두 PC에서 동시에 열지 마세요. 가능하면 동기화 폴더 밖에 클론하고 GitHub로 주고받으세요.")

    code, inside = run_git(["rev-parse", "--is-inside-work-tree"], path)
    if code != 0 or inside != "true":
        info["is_repo"] = False
        children = find_child_repos(path)
        if children:
            names = ", ".join(os.path.relpath(c, path) for c in children[:8])
            add(INFO, "이 폴더 자체는 Git 저장소가 아닙니다 — 하위에 저장소가 있습니다",
                names, "상위 관리 폴더라면 정상입니다. git 명령은 각 저장소 폴더로 들어가 실행하세요.")
            name = os.path.basename(path.rstrip(os.sep))
            dup = os.path.join(path, name)
            if dup in children:
                add(WARN, "중복 폴더 구조로 보입니다",
                    f"바깥 '{name}'에는 .git이 없고 안쪽 '{name}\\{name}'이 진짜 저장소입니다",
                    "바깥 폴더에서 고친 파일은 저장소에 반영되지 않습니다. 의도한 구조가 아니면 안쪽 저장소만 쓰세요.")
        else:
            add(INFO, "일반 폴더입니다(Git 저장소 아님)", "",
                "새로 시작하려면 이 폴더에서 git init -b main, GitHub에 이미 있으면 git clone 을 쓰세요.")
        return {"info": info, "checks": checks}

    info["is_repo"] = True
    _c, top = run_git(["rev-parse", "--show-toplevel"], path)
    top = os.path.abspath(top) if top else path
    info["toplevel"] = top
    if os.path.normcase(top) != os.path.normcase(path):
        add(INFO, "하위 폴더에서 실행했습니다", f"저장소 루트: {top}")
    else:
        add(OK, "Git 저장소 루트", top)

    parent = os.path.dirname(top)
    if os.path.basename(parent).lower() == os.path.basename(top).lower():
        pc, _p = run_git(["-C", parent, "rev-parse", "--is-inside-work-tree"], parent)
        if pc != 0:
            add(WARN, "바깥에 같은 이름의 폴더가 있습니다(중복 폴더 구조)",
                f"바깥 {parent} 는 저장소가 아니고 {top} 가 진짜 저장소입니다",
                "바깥 폴더의 파일을 고치면 Git이 감지하지 못합니다. 의도한 구조(예: 동기화용 바깥 폴더)라면 안쪽에서만 작업하세요.")

    nested = [c for c in find_child_repos(top, depth=3)
              if not os.path.isfile(os.path.join(c, ".git"))]
    if nested:
        add(WARN, "저장소 안에 또 다른 저장소가 있습니다",
            ", ".join(os.path.relpath(n, top) for n in nested[:5]),
            "의도한 서브모듈이 아니라면 안쪽 .git이 바깥 저장소의 추적을 방해합니다. 위치를 정리하세요.")

    _c, branch = run_git(["branch", "--show-current"], top)
    info["branch"] = branch
    hc, _h = run_git(["rev-parse", "--verify", "HEAD"], top)
    if hc != 0:
        add(WARN, "아직 커밋이 하나도 없습니다", f"현재 브랜치: {branch or '(없음)'}",
            "push 전에 git add → git commit 을 먼저 하세요(없으면 'src refspec main does not match any').")
    else:
        _c, cnt = run_git(["rev-list", "--count", "HEAD"], top)
        add(OK, "커밋 이력", f"브랜치 {branch or '(분리된 HEAD)'} · 커밋 {cnt}개")
        if branch and branch != "main":
            add(INFO, f"기본 브랜치 이름이 '{branch}' 입니다",
                "GitHub 새 저장소의 기본값은 main 입니다",
                "맞추려면 git branch -M main (push 명령의 브랜치 이름도 함께 바꾸세요).")

    _c, rem = run_git(["remote", "-v"], top)
    remotes = {}
    for line in rem.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            remotes[parts[0]] = parts[1]
    info["remotes"] = {k: re.sub(r"//[^@/]+@", "//***@", v) for k, v in remotes.items()}
    if not remotes:
        add(INFO, "원격 저장소가 연결되어 있지 않습니다", "로컬 전용 상태",
            "GitHub에 빈 저장소를 만든 뒤 git remote add origin <주소> → git push -u origin main")
    for name, url in remotes.items():
        if url_has_credentials(url):
            add(FAIL, f"원격 주소({name})에 계정·토큰이 들어 있습니다", re.sub(r"//[^@/]+@", "//***@", url),
                f"토큰을 폐기·재발급하고 git remote set-url {name} https://github.com/계정/저장소.git 로 바꾸세요.")
        else:
            if url.startswith("git@") or url.startswith("ssh://"):
                kind = "SSH"
            elif url.startswith("https://") or url.startswith("http://"):
                kind = "HTTPS"
            else:
                kind = "로컬 경로"
            add(OK, f"원격 '{name}'", f"{url} ({kind})")

    if do_fetch and remotes:
        fc, _f = run_git(["fetch", "--all", "--prune"], top)
        add(INFO if fc == 0 else WARN, "git fetch 실행" + ("" if fc == 0 else " 실패(인증·네트워크 확인)"))

    if branch and hc == 0:
        uc, up = run_git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], top)
        if uc != 0:
            if remotes:
                add(WARN, "추적(upstream) 관계가 없습니다", f"{branch} → (없음)",
                    f"처음 한 번 git push -u origin {branch} 로 설정하면 이후 git push / git pull 만으로 됩니다.")
        else:
            info["upstream"] = up
            _c, ab = run_git(["rev-list", "--left-right", "--count", f"HEAD...{up}"], top)
            try:
                ahead, behind = (int(x) for x in ab.split())
            except ValueError:
                ahead = behind = 0
            detail = f"{branch} → {up} · 보낼 커밋 {ahead} · 받을 커밋 {behind}"
            if ahead and behind:
                add(WARN, "로컬과 원격 이력이 갈라졌습니다", detail,
                    "git log --oneline --graph --all 로 확인한 뒤 merge 또는 rebase를 고르세요. 강제 푸시는 피하세요.")
            elif behind:
                add(INFO, "원격에 받을 커밋이 있습니다", detail, "git pull --ff-only")
            elif ahead:
                add(INFO, "아직 올리지 않은 커밋이 있습니다", detail, "git push")
            else:
                add(OK, "추적 관계", detail + ("" if do_fetch else " (마지막 fetch 기준)"))

    _c, st = run_git(["status", "--porcelain"], top)
    changes = [l for l in st.splitlines() if l.strip()]
    if changes:
        add(INFO, f"커밋하지 않은 변경 {len(changes)}건", "", "git status 와 git diff 로 확인하세요.")
    else:
        add(OK, "작업 트리 깨끗함")

    if not os.path.exists(os.path.join(top, ".gitignore")):
        add(WARN, ".gitignore가 없습니다", "", "python tools/gitignore_check.py --fetch 로 확인 → 없으면 --create (다른 PC에서 이미 올렸으면 git pull).")

    _c, tracked = run_git(["ls-files"], top)
    tracked_sensitive = [f for f in tracked.splitlines() if is_sensitive(os.path.basename(f))]
    if tracked_sensitive:
        add(FAIL, "민감 파일이 이미 추적되고 있습니다", ", ".join(tracked_sensitive[:5]),
            "git rm --cached <파일> → .gitignore 추가 → 커밋. 이미 push했다면 키부터 폐기·재발급(22편 8장).")
    _c, untracked = run_git(["ls-files", "--others", "--exclude-standard"], top)
    loose = [f for f in untracked.splitlines() if is_sensitive(os.path.basename(f))]
    if loose:
        add(WARN, "민감 파일이 .gitignore로 제외되지 않았습니다", ", ".join(loose[:5]),
            "git add . 전에 .gitignore에 추가하세요.")
    return {"info": info, "checks": checks}


def overall(result):
    return max((LEVEL_RANK[c["level"]] for c in result["checks"]), default=0)


def to_markdown(result):
    info = result["info"]
    lines = ["# 저장소 진단 결과", "", f"- 대상: `{info.get('path')}`"]
    if info.get("toplevel"):
        lines.append(f"- 저장소 루트: `{info['toplevel']}`")
    lines += ["", "| 수준 | 항목 | 내용 | 조치 |", "|---|---|---|---|"]
    for c in result["checks"]:
        cells = [LABEL[c["level"]], c["title"], c["detail"], c["fix"]]
        lines.append("| " + " | ".join(x.replace("|", "\\|") for x in cells) + " |")
    verdict = {0: "이상 없음", 1: "경고 있음", 2: "실패 있음 — 조치 후 진행"}[overall(result)]
    lines += ["", f"**종합: {verdict}**", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="로컬 Git 저장소 상태 진단(읽기 전용)")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--report", help="마크다운 보고서 저장 경로")
    ap.add_argument("--json", action="store_true", help="JSON으로 출력")
    ap.add_argument("--fetch", action="store_true", help="진단 전에 git fetch 실행(네트워크 사용)")
    a = ap.parse_args(argv)
    res = diagnose(a.path, do_fetch=a.fetch)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        for c in res["checks"]:
            line = f"[{LABEL[c['level']]}] {c['title']}"
            if c["detail"]:
                line += f" — {c['detail']}"
            print(line)
            if c["fix"] and c["level"] in (WARN, FAIL, INFO):
                print(f"        → {c['fix']}")
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(to_markdown(res))
    return overall(res)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
