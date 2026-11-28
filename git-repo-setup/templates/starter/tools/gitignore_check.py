#!/usr/bin/env python3
"""gitignore_check.py — .gitignore 확인·생성·보강 (표준 라이브러리 + git)

저장소 루트에 .gitignore가 있는지, Git이 추적하는지, 다른 PC가 이미 GitHub에 올렸는지,
꼭 필요한 규칙(.env·키 파일 등)이 빠졌는지, 무시해야 할 파일이 이미 추적되는지를 봅니다.
여러 PC에서 같은 저장소를 쓸 때를 고려해 "새로 만들기"와 "받아오기(pull)"를 구분합니다.

사용:
  python tools/gitignore_check.py                  # 확인만(아무것도 바꾸지 않음)
  python tools/gitignore_check.py --fetch          # 원격 최신 상태를 받아 와서 확인(권장)
  python tools/gitignore_check.py --create         # 없으면 대화하며 새로 만들기
  python tools/gitignore_check.py --merge          # 있으면 빠진 필수 규칙만 덧붙이기
  python tools/gitignore_check.py --create --commit --push   # 만들고 커밋·푸시까지
  python tools/gitignore_check.py --create --yes --profile base,python,confidential
종료 코드: 0 이상 없음 · 1 조치 필요(경고) · 2 실패
"""
import argparse
import os
import subprocess
import sys

OK, INFO, WARN, FAIL = "OK", "INFO", "WARN", "FAIL"
RANK = {OK: 0, INFO: 0, WARN: 1, FAIL: 2}
LABEL = {OK: "정상", INFO: "참고", WARN: "경고", FAIL: "실패"}

PROFILES = {
    "base": ("비밀정보·편집기·운영체제 임시 파일 (항상)", [
        "# ── 비밀정보 ─────────────────────────",
        ".env", ".env.*", "!.env.example", "credentials.json", "secrets.json",
        "*.pem", "*.key", "*.pfx", "",
        "# ── 편집기·운영체제 임시 파일 ───────────",
        ".vscode/", ".idea/", "*.tmp", "*.log", "~$*", "Thumbs.db", ".DS_Store"]),
    "python": ("Python 캐시·가상환경", [
        "# ── Python ─────────────────────────",
        "__pycache__/", "*.pyc", ".venv/", "venv/", ".ipynb_checkpoints/"]),
    "node": ("Node.js 패키지 폴더", [
        "# ── Node.js ────────────────────────",
        "node_modules/", "npm-debug.log*"]),
    "outputs": ("빌드·산출물 폴더 (build/ dist/ output/)", [
        "# ── 산출물 ─────────────────────────",
        "build/", "dist/", "output/"]),
    "confidential": ("기밀 자료 폴더 (confidential/ internal-data/ client-documents/)", [
        "# ── 기밀 자료 ───────────────────────",
        "confidential/", "internal-data/", "client-documents/"]),
}
ORDER = ["base", "python", "node", "outputs", "confidential"]

# (시험용 경로, 막아야 하는 이유, 덧붙일 규칙, 적용 조건)
ESSENTIALS = [
    (".env", "API 키·비밀번호를 담는 환경 파일", [".env", ".env.*", "!.env.example"], "always"),
    ("server.pem", "인증서·개인키", ["*.pem"], "always"),
    ("private.key", "개인키", ["*.key"], "always"),
    ("credentials.json", "클라우드 인증 파일", ["credentials.json"], "always"),
    ("~$report.docx", "Office 임시 파일", ["~$*"], "always"),
    ("Thumbs.db", "Windows 썸네일 캐시", ["Thumbs.db"], "always"),
    ("__pycache__/x.pyc", "Python 캐시", ["__pycache__/", "*.pyc"], "python"),
    (".venv/x", "Python 가상환경", [".venv/", "venv/"], "python"),
    ("node_modules/x", "Node.js 패키지", ["node_modules/"], "node"),
]


def git(args, cwd, check=False):
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, "", "git not found"
    if check and p.returncode != 0:
        raise RuntimeError("git " + " ".join(args) + " 실패: " + (p.stderr or p.stdout).strip())
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def detect(top):
    """프로젝트 성격 추정: python / node / outputs 폴더 존재."""
    found = {"python": False, "node": False, "outputs": False}
    for root, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv")]
        if root.count(os.sep) - top.count(os.sep) > 3:
            dirs[:] = []
        for f in files:
            if f.endswith((".py", ".ipynb")) or f in ("requirements.txt", "pyproject.toml"):
                found["python"] = True
            if f == "package.json":
                found["node"] = True
        if root == top and any(d in ("build", "dist", "output") for d in dirs):
            found["outputs"] = True
    return found


def build_content(profiles, extra=None):
    lines = ["# .gitignore — Git이 무시할 파일 규칙 (이 파일 자체는 저장소에 올립니다)",
             "# 이미 추적 중인 파일은 여기 적어도 빠지지 않습니다: git rm --cached <파일>", ""]
    for name in ORDER:
        if name in profiles:
            lines += PROFILES[name][1] + [""]
    extra = [e.strip() for e in (extra or []) if e.strip()]
    if extra:
        lines += ["# ── 이 프로젝트만의 제외 항목 ──────────"] + extra + [""]
    return "\n".join(lines).rstrip() + "\n"


def remote_ref(top):
    """비교할 원격 브랜치: upstream이 있으면 그것, 없으면 origin/<현재 브랜치>."""
    c, up, _ = git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], top)
    if c == 0 and up:
        return up
    _c, br, _ = git(["branch", "--show-current"], top)
    if br:
        c, _o, _ = git(["rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{br}"], top)
        if c == 0:
            return f"origin/{br}"
    return None


def inspect(path, do_fetch=False):
    path = os.path.abspath(path)
    st = {"path": path, "checks": [], "action": None}

    def add(level, title, detail="", fix=""):
        st["checks"].append({"level": level, "title": title, "detail": detail, "fix": fix})

    c, top, _ = git(["rev-parse", "--show-toplevel"], path)
    if c == 127:
        add(FAIL, "Git이 설치되어 있지 않습니다")
        return st
    if c != 0:
        add(FAIL, "Git 저장소가 아닙니다", path, "저장소 폴더로 이동하세요(git rev-parse --show-toplevel).")
        return st
    top = os.path.abspath(top)
    st["top"] = top
    gi = os.path.join(top, ".gitignore")
    st["exists"] = os.path.isfile(gi)
    st["tracked"] = git(["ls-files", "--error-unmatch", ".gitignore"], top)[0] == 0

    _r, remotes, _ = git(["remote"], top)
    if do_fetch and remotes:
        fc, _o, fe = git(["fetch", "--quiet"], top)
        add(INFO if fc == 0 else WARN, "git fetch" + (" 완료" if fc == 0 else " 실패"),
            "" if fc == 0 else fe.splitlines()[-1] if fe else "", "" if fc == 0 else "인증·네트워크를 확인하세요.")
    ref = remote_ref(top) if remotes else None
    st["ref"] = ref
    st["remote_has"] = bool(ref) and git(["cat-file", "-e", f"{ref}:.gitignore"], top)[0] == 0
    if remotes and not do_fetch:
        add(INFO, "원격 비교는 마지막 fetch 기준입니다", ref or "(추적 브랜치 없음)",
            "다른 PC의 변경까지 보려면 --fetch 를 붙이세요.")

    if not st["exists"]:
        if st["remote_has"]:
            st["action"] = "pull"
            add(WARN, "이 PC에는 .gitignore가 없지만 GitHub에는 있습니다",
                f"{ref}:.gitignore", "새로 만들지 말고 git pull --ff-only 로 받아 오세요(새로 만들면 pull이 막힙니다).")
        else:
            st["action"] = "create"
            add(WARN, ".gitignore가 없습니다", "저장소 루트: " + top,
                "python tools/gitignore_check.py --create 로 만든 뒤 커밋·푸시하세요(다른 PC는 pull로 받음).")
        return st

    if not st["tracked"]:
        st["action"] = "commit"
        add(WARN, ".gitignore가 있지만 아직 커밋되지 않았습니다", "",
            "git add .gitignore → git commit → git push (그래야 다른 PC도 같은 규칙을 씁니다).")
    else:
        add(OK, ".gitignore 있음 · Git이 추적 중")

    if st["tracked"] and ref and st["remote_has"]:
        local_blob = git(["rev-parse", "HEAD:.gitignore"], top)[1]
        remote_blob = git(["rev-parse", f"{ref}:.gitignore"], top)[1]
        # 줄바꿈(CRLF/LF) 차이는 무시하고 내용만 비교한다(Windows 자동 변환 대비)
        with open(gi, "rb") as f:
            work_text = f.read().replace(b"\r\n", b"\n")
        try:
            head_text = subprocess.run(["git", "show", "HEAD:.gitignore"], cwd=top, capture_output=True).stdout.replace(b"\r\n", b"\n")
        except OSError:
            head_text = work_text
        if work_text != head_text:
            st["action"] = st["action"] or "commit"
            add(INFO, ".gitignore를 고쳤지만 커밋하지 않았습니다", "", "git add .gitignore → commit → push")
        if local_blob != remote_blob:
            base = git(["merge-base", "HEAD", ref], top)[1]
            behind = git(["rev-list", "--count", f"HEAD..{ref}", "--", ".gitignore"], top)[1]
            ahead = git(["rev-list", "--count", f"{ref}..HEAD", "--", ".gitignore"], top)[1]
            if behind not in ("", "0"):
                st["action"] = st["action"] or "pull"
                add(WARN, "GitHub의 .gitignore가 더 새롭습니다", f"받을 변경 {behind}건",
                    "git pull --ff-only 로 먼저 받으세요.")
            if ahead not in ("", "0"):
                st["action"] = st["action"] or "push"
                add(INFO, "이 PC의 .gitignore 변경을 아직 올리지 않았습니다", f"보낼 변경 {ahead}건", "git push")
            _ = base
    elif st["tracked"] and ref and not st["remote_has"]:
        st["action"] = st["action"] or "push"
        add(INFO, "GitHub에는 아직 .gitignore가 없습니다", ref, "git push 로 올리세요.")

    kinds = detect(top)
    st["detected"] = kinds
    missing = []
    for probe, why, rules, cond in ESSENTIALS:
        if cond != "always" and not kinds.get(cond):
            continue
        # 전역 제외 파일(이 PC에만 있음)은 빼고, 저장소의 .gitignore만으로 판단한다
        no_global = os.path.join(top, ".git", "__no_global_excludes__")
        ic = git(["-c", f"core.excludesFile={no_global}", "check-ignore", "-q", "--no-index", probe], top)[0]
        if ic != 0:
            missing.append((probe, why, rules))
    st["missing"] = missing
    if missing:
        add(WARN, "꼭 필요한 규칙이 빠졌습니다",
            ", ".join(f"{m[0]}({m[1]})" for m in missing),
            "python tools/gitignore_check.py --merge 로 빠진 규칙만 덧붙이세요.")
        st["action"] = st["action"] or "merge"
    else:
        add(OK, "필수 규칙(.env·키·Office 임시 파일 등) 포함")

    _c, out, _ = git(["ls-files", "-ci", "--exclude-standard"], top)
    leaked = [l for l in out.splitlines() if l.strip()]
    st["tracked_ignored"] = leaked
    if leaked:
        add(WARN, "무시 규칙에 해당하지만 이미 추적 중인 파일이 있습니다", ", ".join(leaked[:8]),
            "git rm --cached <파일> 후 커밋(로컬 파일은 남음). 비밀값이었다면 먼저 폐기·재발급.")
    return st


def overall(st):
    return max((RANK[c["level"]] for c in st["checks"]), default=0)


def ask(prompt, default=True, reader=input):
    hint = "[Y/n]" if default else "[y/N]"
    try:
        ans = reader(f"{prompt} {hint} ").strip().lower()
    except EOFError:
        return default
    if not ans:
        return default
    return ans in ("y", "yes", "예", "네", "ㅇ")


def choose_profiles(top, interactive, reader=input, given=None):
    if given:
        prof = [p.strip() for p in given.split(",") if p.strip()]
        bad = [p for p in prof if p not in PROFILES]
        if bad:
            raise ValueError("알 수 없는 프로필: " + ", ".join(bad) + " (가능: " + ", ".join(ORDER) + ")")
        if "base" not in prof:
            prof.insert(0, "base")
        return prof, []
    kinds = detect(top)
    defaults = {"base": True, "python": kinds["python"], "node": kinds["node"],
                "outputs": kinds["outputs"], "confidential": True}
    if not interactive:
        return [p for p in ORDER if defaults[p]], []
    print("\n.gitignore에 넣을 묶음을 고릅니다(엔터 = 추천값).")
    prof = ["base"]
    print(f"  · {PROFILES['base'][0]} — 항상 넣습니다.")
    for p in ORDER[1:]:
        tip = " (이 저장소에서 발견됨)" if kinds.get(p) else ""
        if ask(f"  · {PROFILES[p][0]}{tip} 넣을까요?", defaults[p], reader):
            prof.append(p)
    try:
        extra = reader("  · 이 프로젝트만 따로 뺄 파일·폴더가 있으면 쉼표로 적으세요(예: drafts/,*.hwp) — 없으면 엔터: ")
    except EOFError:
        extra = ""
    return prof, [e for e in extra.split(",") if e.strip()]


def write_file(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def commit_push(top, message, push):
    git(["add", ".gitignore"], top, check=True)
    c, out, err = git(["commit", "-m", message, "--", ".gitignore"], top)
    if c != 0:
        print("커밋하지 않았습니다: " + (err or out).splitlines()[-1] if (err or out) else "커밋하지 않았습니다.")
        return False
    print("커밋: " + out.splitlines()[0])
    if push:
        c, out, err = git(["push"], top)
        msg = (err or out).strip().splitlines()
        print(("푸시 완료" if c == 0 else "푸시 실패 — 먼저 git pull --ff-only 후 다시 git push") +
              (": " + msg[-1] if msg else ""))
        return c == 0
    return True


def print_checks(st):
    for c in st["checks"]:
        line = f"[{LABEL[c['level']]}] {c['title']}"
        if c["detail"]:
            line += f" — {c['detail']}"
        print(line)
        if c["fix"] and c["level"] != OK:
            print(f"        → {c['fix']}")


def to_markdown(st):
    lines = ["# .gitignore 점검 결과", "", f"- 저장소 루트: `{st.get('top', st['path'])}`",
             f"- 권장 조치: **{ACTION_TEXT.get(st['action'], '없음')}**", "",
             "| 수준 | 항목 | 내용 | 조치 |", "|---|---|---|---|"]
    for c in st["checks"]:
        cells = [LABEL[c["level"]], c["title"], c["detail"], c["fix"]]
        lines.append("| " + " | ".join(x.replace("|", "\\|") for x in cells) + " |")
    return "\n".join(lines) + "\n"


ACTION_TEXT = {"create": "새로 만들기(--create) 후 커밋·푸시", "pull": "git pull로 받아 오기(새로 만들지 않음)",
               "commit": "커밋·푸시", "push": "git push", "merge": "빠진 규칙 덧붙이기(--merge) 후 커밋·푸시"}


def main(argv=None, reader=input):
    ap = argparse.ArgumentParser(description=".gitignore 확인·생성·보강")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--fetch", action="store_true", help="확인 전에 git fetch(다른 PC 변경 반영)")
    ap.add_argument("--create", action="store_true", help="없으면 새로 만들기")
    ap.add_argument("--merge", action="store_true", help="있으면 빠진 필수 규칙만 덧붙이기")
    ap.add_argument("--profile", help="묶음 직접 지정: " + ",".join(ORDER))
    ap.add_argument("--extra", default="", help="추가 제외 항목(쉼표 구분)")
    ap.add_argument("--yes", action="store_true", help="묻지 않고 추천값으로 진행")
    ap.add_argument("--commit", action="store_true", help=".gitignore만 커밋")
    ap.add_argument("--push", action="store_true", help="커밋 후 git push")
    ap.add_argument("--force", action="store_true", help="GitHub에 이미 있어도 새로 만들기(권하지 않음)")
    ap.add_argument("--report", help="마크다운 보고서 저장 경로")
    a = ap.parse_args(argv)
    interactive = not a.yes and sys.stdin is not None and sys.stdin.isatty() if reader is input else not a.yes

    st = inspect(a.path, do_fetch=a.fetch)
    print_checks(st)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)) or ".", exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(to_markdown(st))
    if "top" not in st:
        return 2
    top = st["top"]
    gi = os.path.join(top, ".gitignore")
    print(f"\n권장 조치: {ACTION_TEXT.get(st['action'], '없음')}")

    changed = False
    if a.create:
        if st["exists"]:
            print("이미 .gitignore가 있습니다. 빠진 규칙을 보태려면 --merge 를 쓰세요.")
        elif st["remote_has"] and not a.force:
            print("GitHub에 이미 .gitignore가 있습니다. 새로 만들지 않고 멈춥니다 → git pull --ff-only")
            return 1
        else:
            try:
                prof, extra = choose_profiles(top, interactive, reader, a.profile)
            except ValueError as e:
                print("입력 오류: " + str(e))
                return 2
            extra += [e for e in a.extra.split(",") if e.strip()]
            text = build_content(prof, extra)
            print("\n── 만들 내용 미리보기 ──\n" + text + "────────────────────")
            if interactive and not ask(".gitignore를 이 내용으로 만들까요?", False, reader):
                print("만들지 않았습니다.")
                return 1
            write_file(gi, text)
            print("만들었습니다: " + gi)
            changed = True
    elif a.merge:
        if not st["exists"]:
            print(".gitignore가 없습니다. --create 를 쓰세요.")
            return 1
        rules = []
        for _p, _w, rr in st.get("missing", []):
            rules += [r for r in rr if r not in rules]
        if not rules:
            print("덧붙일 필수 규칙이 없습니다.")
        else:
            block = "\n# ── gitignore_check.py가 보탠 필수 규칙 ──\n" + "\n".join(rules) + "\n"
            print("\n── 덧붙일 내용 ──" + block + "────────────────")
            if interactive and not ask("기존 내용은 그대로 두고 위 규칙만 덧붙일까요?", False, reader):
                print("바꾸지 않았습니다.")
                return 1
            with open(gi, "rb") as f:
                old = f.read().decode("utf-8", errors="replace")
            nl = "\r\n" if "\r\n" in old else "\n"
            sep = "" if old.endswith(("\n", "\r\n")) or not old else nl
            with open(gi, "w", encoding="utf-8", newline="") as f:
                f.write(old + sep + block.replace("\n", nl))
            print("덧붙였습니다: " + gi)
            changed = True

    if changed:
        after = inspect(top)
        leaked = after.get("tracked_ignored") or []
        if leaked:
            print("\n※ 이미 추적 중이라 새 규칙으로 빠지지 않는 파일: " + ", ".join(leaked[:8]))
            print("  → git rm --cached <파일> 후 커밋하세요.")

    if a.commit or a.push:
        dirty = git(["status", "--porcelain", "--", ".gitignore"], top)[1]
        if not dirty:
            print("커밋할 .gitignore 변경이 없습니다.")
        else:
            msg = "Add .gitignore" if not st["tracked"] else "Update .gitignore"
            if interactive and not ask(f"'{msg}'로 커밋{'·푸시' if a.push else ''}할까요?", True, reader):
                print("커밋하지 않았습니다.")
                return 1
            commit_push(top, msg, a.push)
        return 0
    if changed:
        msg = "Update .gitignore" if st["tracked"] else "Add .gitignore"
        print(f"\n다음: git add .gitignore → git commit -m \"{msg}\" → git push"
              "  (다른 PC는 git pull 로 받습니다)")
        return 0
    return overall(st)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
