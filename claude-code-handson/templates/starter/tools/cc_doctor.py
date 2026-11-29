#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""cc_doctor.py — Claude Code 작업 폴더 점검 (Python 3 표준 라이브러리만 사용, 아무것도 바꾸지 않음)

`claude doctor`가 설치 상태를 본다면, 이 도구는 '이 프로젝트 폴더가 안전하고 가볍게 준비됐는지'를 본다.
  1. 폴더       : 홈·바탕화면·시스템 폴더에서 실행하지 않는지, Git 저장소인지
  2. 지침       : CLAUDE.md 길이(200줄 안쪽), AGENTS.md가 있으면 CLAUDE.md가 가져오는지(@AGENTS.md)
  3. 비밀 차단  : .env·인증 파일이 settings.json의 deny 규칙과 .gitignore에 있는지
                 (CLAUDE.md에 "열지 마"라고만 쓴 것은 강제되지 않음)
  4. 권한       : 기본 모드가 bypassPermissions가 아닌지, allow에 Bash(*) 같은 통째 허용이 없는지
  5. 훅         : settings.json이 가리키는 훅 파일이 실제로 있는지
  6. 스킬       : .claude/skills/*/SKILL.md의 name·description·allowed-tools 도구 이름

종료 코드: 0 정상 · 1 경고 · 2 실패
실행:  python tools/cc_doctor.py            (현재 폴더)
       python tools/cc_doctor.py D:\work\study-cc --report work/doctor.md
"""
import argparse
import json
import os
import re
import sys

OK, WARN, FAIL = 0, 1, 2
LABEL = {OK: "정상", WARN: "경고", FAIL: "실패"}
KNOWN_TOOLS = {
    "Read", "Edit", "Write", "MultiEdit", "Bash", "PowerShell", "Glob", "Grep", "WebFetch", "WebSearch",
    "NotebookEdit", "Agent", "Task", "TodoWrite", "Skill", "SlashCommand", "Monitor", "LS",
}
SECRET_FILES = (".env", "credentials.json", "*.pem", "*.key")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DANGER_DIRS = {"desktop", "바탕 화면", "바탕화면", "system32", "windows", "documents", "문서"}


class R:
    def __init__(self):
        self.items = []

    def add(self, lv, sec, msg):
        self.items.append((lv, sec, msg))

    @property
    def code(self):
        return max([x[0] for x in self.items], default=OK)

    def text(self, root):
        out = [f"# Claude Code 작업 폴더 점검: {root}", ""]
        sec = None
        for lv, s, m in self.items:
            if s != sec:
                out += ["", f"## {s}"]
                sec = s
            out.append(f"- [{LABEL[lv]}] {m}")
        nf = sum(1 for x in self.items if x[0] == FAIL)
        nw = sum(1 for x in self.items if x[0] == WARN)
        out += ["", f"결과: {LABEL[self.code]} (실패 {nf} · 경고 {nw})"]
        return "\n".join(out)


def read(p):
    with open(p, "r", encoding="utf-8-sig") as f:
        return f.read()


def load_json(p, r, sec):
    try:
        return json.loads(read(p))
    except json.JSONDecodeError as e:
        r.add(FAIL, sec, f"{os.path.relpath(p)} JSON 문법 오류: {e.msg} ({e.lineno}행) — Claude Code가 설정을 무시함")
        return None


def frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fm, cur = {}, None
    for ln in lines[1:]:
        if ln.strip() == "---":
            return fm
        if ln and ln[0] not in " \t" and ":" in ln:
            k, v = ln.split(":", 1)
            cur = k.strip()
            fm[cur] = v.strip().strip("\"'")
        elif cur:
            fm[cur] = (fm[cur] + " " + ln.strip()).strip()
    return None


def check(root):
    r = R()
    root = os.path.abspath(root)
    base = os.path.basename(root).lower()
    home = os.path.abspath(os.path.expanduser("~"))

    # 1 폴더
    S = "1. 작업 폴더"
    if root == home or base in DANGER_DIRS or root in ("/", "C:\\") or re.match(r"^[A-Za-z]:\\?$", root):
        r.add(FAIL, S, f"'{root}'는 작업 전용 폴더가 아님 — 빈 폴더(예: study-cc)를 만들고 그 안에서 claude 실행")
    else:
        r.add(OK, S, f"작업 폴더: {root}")
    n_files = sum(len(fs) for _b, _d, fs in os.walk(root) if ".git" not in _b and "node_modules" not in _b)
    if n_files > 5000:
        r.add(WARN, S, f"파일 {n_files:,}개 — 너무 넓은 폴더일 수 있음. 일 단위 폴더로 좁히기")
    if os.path.isdir(os.path.join(root, ".git")):
        r.add(OK, S, "Git 저장소 — 커밋으로 되돌릴 지점을 만들 수 있음")
    else:
        r.add(WARN, S, "Git 저장소가 아님 — 바이브 코딩 전 `git init` 후 첫 커밋 권장(되돌리기 안전벨트)")

    # 2 지침
    S = "2. 지침 파일"
    cm = next((p for p in (os.path.join(root, "CLAUDE.md"), os.path.join(root, ".claude", "CLAUDE.md")) if os.path.isfile(p)), None)
    am = os.path.join(root, "AGENTS.md")
    claude_text = read(cm) if cm else ""
    if cm:
        n = len(claude_text.splitlines())
        (r.add(WARN, S, f"CLAUDE.md {n}줄 — 200줄 안쪽 권장. 긴 절차는 스킬로") if n > 200
         else r.add(OK, S, f"CLAUDE.md {n}줄"))
        if os.path.isfile(am) and "@AGENTS.md" not in claude_text:
            r.add(WARN, S, "AGENTS.md가 있는데 CLAUDE.md가 가져오지 않음 — CLAUDE.md가 있으면 Claude Code는 기본적으로 CLAUDE.md만 읽음. 첫 줄에 @AGENTS.md")
    elif os.path.isfile(am):
        r.add(OK, S, "AGENTS.md만 있음 — 최신 Claude Code는 CLAUDE.md가 없을 때 AGENTS.md를 읽음")
    else:
        r.add(WARN, S, "CLAUDE.md·AGENTS.md 없음 — /init 으로 만들거나 키트의 CLAUDE.md 복사")

    # 3·4·5 settings
    sp = os.path.join(root, ".claude", "settings.json")
    st = load_json(sp, r, "3. 비밀 파일 차단") if os.path.isfile(sp) else None
    perms = (st or {}).get("permissions", {}) if isinstance(st, dict) else {}
    deny = " ".join(perms.get("deny", []))
    S = "3. 비밀 파일 차단"
    if st is None and not os.path.isfile(sp):
        r.add(WARN, S, ".claude/settings.json 없음 — 비밀 파일 차단(deny)은 설정 파일로 해야 강제됨")
    has_env_rule = bool(re.search(r"Read\([^)]*\.env", deny))
    if os.path.isfile(sp):
        (r.add(OK, S, "permissions.deny에 .env 읽기 차단 있음") if has_env_rule
         else r.add(WARN, S, "permissions.deny에 Read(./.env) 같은 차단 규칙이 없음"))
    if re.search(r"\.env|비밀|credential|인증키", claude_text) and not has_env_rule:
        r.add(WARN, S, "CLAUDE.md에 비밀 파일 금지를 적었지만 deny 규칙이 없음 — CLAUDE.md는 '부탁'일 뿐 강제되지 않음")
    env_exists = os.path.isfile(os.path.join(root, ".env"))
    gi = read(os.path.join(root, ".gitignore")) if os.path.isfile(os.path.join(root, ".gitignore")) else ""
    gi_env = bool(re.search(r"(?m)^\s*\.env(\s|$|\*)", gi))
    if env_exists and not gi_env:
        r.add(FAIL, S, ".env가 있는데 .gitignore에 없음 — 커밋·푸시하면 비밀키가 공개됨")
    elif gi_env:
        r.add(OK, S, ".gitignore에 .env 있음")
    else:
        r.add(WARN, S, ".gitignore에 .env 규칙 없음 — 미리 넣어 두기")
    if deny and "Bash(" not in deny and has_env_rule:
        r.add(OK, S, "참고: deny는 Claude의 파일 도구와 cat 같은 명령에 적용되고, 스크립트가 직접 여는 파일까지 막으려면 /sandbox")

    S = "4. 권한 모드"
    mode = perms.get("defaultMode", "")
    if mode == "bypassPermissions":
        r.add(FAIL, S, "defaultMode가 bypassPermissions — 컨테이너·VM 밖에서는 쓰지 않기. 줄이고 싶으면 auto 또는 acceptEdits")
    elif mode:
        r.add(OK, S, f"defaultMode: {mode}")
    allow = perms.get("allow", [])
    broad = [a for a in allow if a.strip() in ("Bash", "Bash(*)", "Bash(**)", "*")]
    if broad:
        r.add(WARN, S, f"통째 허용 {broad} — 명령 단위로 좁히기(예: Bash(npm test *))")
    if os.path.isfile(sp) and not mode and not broad:
        r.add(OK, S, "기본 모드 설정 없음(제품 기본값 사용)")

    S = "5. 훅"
    hooks = (st or {}).get("hooks", {}) if isinstance(st, dict) else {}
    if not hooks:
        r.add(OK, S, "설정된 훅 없음")
    for ev, groups in hooks.items():
        for g in groups or []:
            for h in g.get("hooks", []):
                parts = [h.get("command", "")] + list(h.get("args", []))
                for p in parts:
                    if not isinstance(p, str):
                        continue
                    m = re.search(r"\$\{?CLAUDE_PROJECT_DIR\}?[/\\]?(.+)", p)
                    if m:
                        f = os.path.join(root, m.group(1).replace("/", os.sep))
                        (r.add(OK, S, f"{ev}: {m.group(1)} 있음") if os.path.isfile(f)
                         else r.add(FAIL, S, f"{ev}: {m.group(1)} 파일이 없음"))

    # 6 스킬
    S = "6. 프로젝트 스킬"
    sk = os.path.join(root, ".claude", "skills")
    if not os.path.isdir(sk):
        r.add(OK, S, ".claude/skills 없음(스킬을 쓰면 여기에)")
    else:
        for d in sorted(os.listdir(sk)):
            p = os.path.join(sk, d)
            if not os.path.isdir(p):
                continue
            md = os.path.join(p, "SKILL.md")
            if not os.path.isfile(md):
                inner = [x for x in os.listdir(p) if os.path.isfile(os.path.join(p, x, "SKILL.md"))]
                r.add(FAIL, S, f"{d}: SKILL.md 없음" + (f" (한 겹 더 들어감: {d}/{inner[0]}/)" if inner else ""))
                continue
            fm = frontmatter(read(md))
            if fm is None:
                r.add(FAIL, S, f"{d}: 머리말(---) 없음")
                continue
            name, desc = fm.get("name", ""), fm.get("description", "")
            if not NAME_RE.match(name or "") or name != d:
                r.add(FAIL, S, f"{d}: name '{name}' — 소문자·하이픈, 폴더 이름과 같게")
            if not desc:
                r.add(FAIL, S, f"{d}: description 없음")
            elif not any(k in desc for k in ("때", "경우", "사용", "when", "When")):
                r.add(WARN, S, f"{d}: description에 '언제 쓰는지'가 없음")
            tools = fm.get("allowed-tools", "")
            if tools:
                names = {re.sub(r"\(.*$", "", t).strip() for t in re.split(r"[,\s]+(?![^(]*\))", tools) if t.strip()}
                bad = sorted(n for n in names if n and n not in KNOWN_TOOLS and not n.startswith("mcp__"))
                if bad:
                    r.add(WARN, S, f"{d}: allowed-tools의 {bad}는 Claude Code 도구 이름이 아님(Read·Edit·Write·Bash 등). "
                                   "또 allowed-tools는 '제한'이 아니라 '미리 허락' — 제한은 disallowed-tools")
            if not any(lv == FAIL and m.startswith(d + ":") for lv, s, m in r.items):
                r.add(OK, S, f"{d}: 머리말 정상")
    return r


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Claude Code 작업 폴더 점검")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    r = check(a.root)
    t = r.text(os.path.abspath(a.root))
    print(t)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(t + "\n")
    return r.code


if __name__ == "__main__":
    sys.exit(main())
