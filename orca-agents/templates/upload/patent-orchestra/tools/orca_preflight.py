#!/usr/bin/env python3
"""orca_preflight.py — Orca에 프로젝트를 올리기 전 점검 (표준 라이브러리 + git, 읽기 전용)

Orca가 워크트리를 만들고 에이전트를 여러 개 돌리기 전에 막히는 지점을 미리 봅니다.
  · Git 저장소인지, 최초 커밋(기준 브랜치)이 있는지
  · orca.yaml 의 worktree.sharedDirectories 항목이 Orca 규칙에 맞는지(폴더·gitignore·미추적)
  · .worktreeinclude 항목이 규칙에 맞는지(글자 그대로의 경로만, glob·! 불가, gitignore된 것만)
  · AGENTS.md / CLAUDE.md(@AGENTS.md 가져오기) / 스킬 폴더 동기화(.agents/skills ↔ .claude/skills)
  · 기밀 폴더·.env가 제외되는지, 이미 만들어진 워크트리 목록
아무것도 바꾸지 않습니다.

사용:
  python tools/orca_preflight.py                 # 현재 폴더
  python tools/orca_preflight.py D:\\work\\patent-project --report work/preflight.md
종료 코드: 0 이상 없음 · 1 경고 · 2 실패
"""
import argparse
import os
import re
import subprocess
import sys

OK, INFO, WARN, FAIL = "OK", "INFO", "WARN", "FAIL"
RANK = {OK: 0, INFO: 0, WARN: 1, FAIL: 2}
LABEL = {OK: "정상", INFO: "참고", WARN: "경고", FAIL: "실패"}
GLOB_CHARS = set("*?[]")


def git(args, cwd):
    try:
        p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return 127, ""
    return p.returncode, (p.stdout or "").strip()


def parse_orca_yaml(text):
    """orca.yaml에서 worktree.sharedDirectories 목록만 읽는 작은 파서(PyYAML 없이).
    반환: (목록, 경고 문자열 목록)"""
    items, notes = [], []
    in_worktree = in_shared = False
    wt_indent = sd_indent = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if "\t" in raw[:indent + 1]:
            notes.append("탭 문자로 들여쓰기 — YAML은 공백만 허용")
        s = line.strip()
        if indent == 0:
            in_worktree = s.startswith("worktree:")
            in_shared = False
            wt_indent = None
            continue
        if in_worktree:
            if wt_indent is None:
                wt_indent = indent
            if indent == wt_indent:
                in_shared = s.startswith("sharedDirectories:")
                sd_indent = None
                rest = s[len("sharedDirectories:"):].strip() if in_shared else ""
                if in_shared and rest.startswith("["):
                    items += [x.strip().strip("'\"") for x in rest.strip("[]").split(",") if x.strip()]
                    in_shared = False
                continue
            if in_shared and s.startswith("- "):
                items.append(s[2:].strip().strip("'\""))
    return items, notes


def is_ignored(top, rel):
    return git(["check-ignore", "-q", "--no-index", rel], top)[0] == 0


def is_tracked(top, rel):
    c, out = git(["ls-files", "--", rel], top)
    return c == 0 and bool(out)


def skill_names(folder):
    if not os.path.isdir(folder):
        return {}
    out = {}
    for name in sorted(os.listdir(folder)):
        d = os.path.join(folder, name)
        if os.path.isdir(d):
            out[name] = os.path.isfile(os.path.join(d, "SKILL.md"))
    return out


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def check(path):
    path = os.path.abspath(path)
    res = {"path": path, "checks": []}

    def add(level, title, detail="", fix=""):
        res["checks"].append({"level": level, "title": title, "detail": detail, "fix": fix})

    c, top = git(["rev-parse", "--show-toplevel"], path)
    if c == 127:
        add(FAIL, "Git이 설치되어 있지 않습니다", "", "Git을 설치한 뒤 다시 실행하세요.")
        return res
    if c != 0:
        add(FAIL, "Git 저장소가 아닙니다", path,
            "Orca는 git 워크트리로 일합니다: git init -b main → 파일 추가 → git add . → git commit -m \"initial commit\"")
        return res
    top = os.path.abspath(top)
    res["top"] = top
    if os.path.normcase(top) != os.path.normcase(path):
        add(INFO, "하위 폴더에서 실행했습니다", f"저장소 루트: {top}", "Orca에는 저장소 루트를 프로젝트로 추가하세요.")

    if git(["rev-parse", "--verify", "HEAD"], top)[0] != 0:
        add(FAIL, "최초 커밋이 없습니다(워크트리의 기준점 없음)", "",
            "git add . → git commit -m \"initial commit\" 후 워크트리를 만드세요.")
    else:
        _c, br = git(["branch", "--show-current"], top)
        add(OK, "최초 커밋 있음", f"현재 브랜치 {br or '(분리된 HEAD)'}")
        _c, remotes = git(["remote"], top)
        if not remotes:
            add(INFO, "원격(origin)이 없습니다", "로컬 전용 — Orca의 기준 브랜치는 로컬 main을 씁니다",
                "여러 PC에서 쓰려면 GitHub 비공개 저장소에 연결하세요(37편).")

    # orca.yaml
    oy = os.path.join(top, "orca.yaml")
    shared = []
    if os.path.isfile(oy):
        shared, notes = parse_orca_yaml(read(oy))
        for n in notes:
            add(WARN, "orca.yaml 형식", n, "들여쓰기는 공백 2칸으로 맞추세요.")
        if not shared:
            add(INFO, "orca.yaml에 worktree.sharedDirectories가 없습니다", "", "공유할 큰 폴더가 없으면 그대로 두어도 됩니다.")
        for d in shared:
            full = os.path.join(top, d)
            if any(ch in GLOB_CHARS for ch in d):
                add(WARN, f"sharedDirectories '{d}' — 패턴은 쓸 수 없습니다", "", "글자 그대로의 폴더 이름을 적으세요.")
            elif not os.path.isdir(full):
                add(WARN, f"sharedDirectories '{d}' — 원본 폴더에 없습니다", "Orca는 없는 항목을 건너뜁니다",
                    "먼저 원본 체크아웃에서 만들거나(예: npm install) 목록에서 빼세요.")
            elif is_tracked(top, d):
                add(WARN, f"sharedDirectories '{d}' — Git이 추적하는 폴더입니다", "Orca는 추적 중인 항목을 건너뜁니다",
                    ".gitignore에 넣고 git rm -r --cached 로 추적을 멈추세요.")
            elif not is_ignored(top, d + "/"):
                add(WARN, f"sharedDirectories '{d}' — .gitignore로 제외되지 않았습니다", "Orca 규칙: 제외된 폴더만 공유",
                    f".gitignore에 {d}/ 를 추가하세요.")
            else:
                add(OK, f"공유 폴더 '{d}'", "모든 워크트리가 원본을 함께 씀(복사 아님)")
    else:
        add(INFO, "orca.yaml 없음", "", "node_modules·.venv 같은 큰 폴더를 워크트리마다 다시 받지 않으려면 만드세요.")

    # .worktreeinclude
    wi = os.path.join(top, ".worktreeinclude")
    if os.path.isfile(wi):
        n = 0
        for raw in read(wi).splitlines():
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            n += 1
            if s.startswith("!") or any(ch in GLOB_CHARS for ch in s):
                add(WARN, f".worktreeinclude '{s}' — glob·부정(!)은 건너뜁니다", "", "파일 경로를 한 줄에 하나씩 그대로 적으세요.")
                continue
            full = os.path.join(top, s)
            if not os.path.exists(full):
                add(WARN, f".worktreeinclude '{s}' — 원본에 없습니다", "복사되지 않습니다", "원본 체크아웃에 파일을 만들어 두세요.")
            elif is_tracked(top, s):
                add(INFO, f".worktreeinclude '{s}' — 이미 커밋된 파일", "워크트리에 원래 들어 있어 복사할 필요 없음", "목록에서 빼세요.")
            elif not is_ignored(top, s):
                add(WARN, f".worktreeinclude '{s}' — .gitignore로 제외되지 않았습니다", "Orca 규칙: 제외된 것만 복사",
                    f".gitignore에 {s} 를 추가하세요(비밀값 파일이면 특히).")
            elif s.rstrip("/") in [x.rstrip("/") for x in shared]:
                add(INFO, f".worktreeinclude '{s}' — 이미 공유 폴더", "다시 복사하지 않습니다")
            else:
                add(OK, f"복사 항목 '{s}'", "새 워크트리마다 각자 사본")
        if n == 0:
            add(INFO, ".worktreeinclude가 비어 있습니다")
    else:
        add(INFO, ".worktreeinclude 없음", "", ".env처럼 워크트리마다 있어야 하는 제외 파일이 있으면 만드세요.")

    # 지침 파일
    agents = os.path.join(top, "AGENTS.md")
    claude = os.path.join(top, "CLAUDE.md")
    if os.path.isfile(agents):
        add(OK, "AGENTS.md 있음", "Codex·Antigravity 등 대부분의 에이전트가 읽는 공통 지침")
    else:
        add(WARN, "AGENTS.md가 없습니다", "", "프로젝트 규칙(금지 사항·보고 형식·기밀 처리)을 AGENTS.md에 적으세요.")
    if os.path.isfile(claude):
        if re.search(r"(^|\s)@AGENTS\.md", read(claude)):
            add(OK, "CLAUDE.md가 @AGENTS.md를 가져옵니다", "Claude Code도 같은 규칙을 읽음")
        else:
            add(INFO, "CLAUDE.md가 AGENTS.md를 가져오지 않습니다", "", "CLAUDE.md 첫 줄에 @AGENTS.md 를 넣으면 규칙을 한 곳에서 관리합니다.")
    elif os.path.isfile(agents):
        add(WARN, "CLAUDE.md가 없습니다", "Claude Code는 AGENTS.md를 직접 읽지 않을 수 있습니다",
            "CLAUDE.md를 만들고 첫 줄에 @AGENTS.md 를 적으세요.")

    # 스킬 폴더
    a_sk = skill_names(os.path.join(top, ".agents", "skills"))
    c_sk = skill_names(os.path.join(top, ".claude", "skills"))
    for name, has in a_sk.items():
        if not has:
            add(FAIL, f"스킬 '{name}'에 SKILL.md가 없습니다", ".agents/skills/" + name, "폴더 바로 아래에 SKILL.md가 있어야 인식됩니다.")
    if a_sk:
        missing = [n for n in a_sk if n not in c_sk]
        if missing:
            add(WARN, "Claude Code용 스킬 사본이 없습니다", ", ".join(missing),
                "python tools/skillkit.py sync 로 .agents/skills → .claude/skills 를 맞추세요.")
        else:
            add(OK, f"프로젝트 스킬 {len(a_sk)}개", ".agents/skills(Codex·Antigravity) + .claude/skills(Claude Code)")

    # 기밀·비밀
    for probe, why in ((".env", "비밀값"), ("confidential/x", "기밀 폴더"), ("inbox/x", "받은 자료")):
        if os.path.exists(os.path.join(top, probe.split("/")[0])) and not is_ignored(top, probe):
            add(WARN, f"{probe.split('/')[0]} 가 .gitignore로 제외되지 않습니다", why,
                "커밋·워크트리 사이에 퍼지지 않도록 .gitignore에 추가하세요.")

    # 워크트리 현황
    _c, wl = git(["worktree", "list", "--porcelain"], top)
    count = sum(1 for l in wl.splitlines() if l.startswith("worktree "))
    prunable = sum(1 for l in wl.splitlines() if l.startswith("prunable"))
    add(INFO, f"워크트리 {count}개(원본 포함)", "", "")
    if prunable:
        add(WARN, f"사라진 워크트리 기록 {prunable}개", "폴더는 지워졌는데 기록이 남음", "git worktree prune")
    return res


def overall(res):
    return max((RANK[c["level"]] for c in res["checks"]), default=0)


def to_markdown(res):
    lines = ["# Orca 사전 점검 결과", "", f"- 대상: `{res.get('top', res['path'])}`", "",
             "| 수준 | 항목 | 내용 | 조치 |", "|---|---|---|---|"]
    for c in res["checks"]:
        lines.append("| " + " | ".join(x.replace("|", "\\|") for x in
                                        (LABEL[c["level"]], c["title"], c["detail"], c["fix"])) + " |")
    lines += ["", "**종합: " + {0: "이상 없음", 1: "경고 있음", 2: "실패 있음 — 조치 후 Orca에 추가"}[overall(res)] + "**", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Orca 사전 점검(읽기 전용)")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    res = check(a.path)
    for c in res["checks"]:
        line = f"[{LABEL[c['level']]}] {c['title']}" + (f" — {c['detail']}" if c["detail"] else "")
        print(line)
        if c["fix"] and c["level"] != OK:
            print("        → " + c["fix"])
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(to_markdown(res))
    return overall(res)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
