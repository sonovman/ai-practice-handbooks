#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""codex_doctor.py — Codex CLI 작업 폴더·설정 점검 (표준 라이브러리만, 아무것도 바꾸지 않음)

  1. 작업 폴더 : 홈·바탕화면·드라이브 루트가 아닌지, Git 저장소인지
  2. AGENTS.md : 파일 이름이 정확한지(agent.md·Agents.md 같은 이름은 읽히지 않음), 32KiB 한도
  3. 스킬      : .agents/skills/<이름>/SKILL.md 폴더 구조인지(낱장 skill-*.md는 스킬로 인식 안 됨),
                 name·description 머리말
  4. 설정      : ~/.codex/config.toml 과 프로젝트 .codex/config.toml — TOML 문법, 위험한 권한 조합,
                 더 이상 지원하지 않는 approval_policy="untrusted", MCP 서버 목록, 상태줄
  5. 비밀값    : config.toml에 토큰이 평문으로 들어 있지 않은지, .env가 .gitignore에 있는지

종료 코드: 0 정상 · 1 경고 · 2 실패
실행:  python tools/codex_doctor.py               (현재 폴더 + 내 ~/.codex)
       python tools/codex_doctor.py D:\work\game --codex-home D:\tmp\codexhome --report work/doctor.md
"""
import argparse
import os
import re
import sys

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

OK, WARN, FAIL = 0, 1, 2
LABEL = {OK: "정상", WARN: "경고", FAIL: "실패"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DANGER = {"desktop", "바탕 화면", "바탕화면", "documents", "문서", "downloads", "system32"}
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9\-]{20,}|AIza[0-9A-Za-z_\-]{30,})")
LIMIT = 32 * 1024


class R:
    def __init__(self):
        self.items = []

    def add(self, lv, sec, msg):
        self.items.append((lv, sec, msg))

    @property
    def code(self):
        return max([x[0] for x in self.items], default=OK)

    def text(self, title):
        out, sec = [f"# Codex 점검: {title}"], None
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
    with open(p, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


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


def parse_toml(path, r, sec):
    txt = read(path)
    if tomllib is None:
        r.add(WARN, sec, f"{path}: Python 3.11 미만이라 TOML 문법 검사를 건너뜀(Python 업데이트 권장)")
        return None, txt
    try:
        return tomllib.loads(txt), txt
    except tomllib.TOMLDecodeError as e:
        r.add(FAIL, sec, f"{path}: TOML 문법 오류 — {e}. 이 파일 하나가 깨지면 CLI·IDE 확장·데스크톱 앱이 함께 설정을 못 읽음")
        return None, txt


def check_config(path, r, sec, project=False):
    data, txt = parse_toml(path, r, sec)
    where = "프로젝트" if project else "사용자"
    if SECRET_RE.search(txt):
        r.add(FAIL, sec, f"{where} config.toml에 토큰처럼 보이는 값이 평문으로 있음 — 환경 변수로 옮기고 토큰은 폐기·재발급")
    if data is None:
        return
    r.add(OK, sec, f"{where} config.toml 문법 정상: {path}")
    sb = data.get("sandbox_mode")
    ap = data.get("approval_policy")
    dp = data.get("default_permissions")
    if ap == "untrusted":
        r.add(FAIL, sec, "approval_policy = \"untrusted\"는 더 이상 지원하지 않아 실행이 막힐 수 있음 — \"on-request\"로")
    if sb == "danger-full-access" or dp == ":danger-full-access":
        lv = FAIL if ap == "never" else WARN
        r.add(lv, sec, f"샌드박스 해제(danger-full-access){' + 승인 안 받음(never)' if ap == 'never' else ''} — 격리된 PC·컨테이너가 아니면 workspace-write + on-request")
    elif sb or ap or dp:
        r.add(OK, sec, f"권한: sandbox_mode={sb or '-'} · approval_policy={ap or '-'} · default_permissions={dp or '-'}")
    if dp and (sb or "sandbox_workspace_write" in data):
        r.add(WARN, sec, "default_permissions와 옛 sandbox_mode 설정을 함께 쓰면 옛 설정이 우선함 — 한쪽만")
    if data.get("model"):
        r.add(OK, sec, f"기본 모델 지정: {data['model']} (이름은 자주 바뀌니 /model 목록과 맞는지 확인)")
    mcp = data.get("mcp_servers", {}) or {}
    for name, conf in mcp.items():
        if not isinstance(conf, dict):
            continue
        tgt = conf.get("url") or conf.get("command") or "(?)"
        r.add(OK, sec, f"MCP 서버 '{name}': {tgt}")
        env = conf.get("env", {}) or {}
        if any(isinstance(v, str) and SECRET_RE.search(v) for v in env.values()):
            r.add(FAIL, sec, f"MCP '{name}'의 env에 토큰 평문 — env_vars로 환경 변수 이름만 넘기기")
    tui = data.get("tui", {}) or {}
    if tui.get("status_line"):
        r.add(OK, sec, "상태줄 항목: " + ", ".join(tui["status_line"]))


def check(root, codex_home):
    r = R()
    root = os.path.abspath(root)
    home = os.path.abspath(os.path.expanduser("~"))

    S = "1. 작업 폴더"
    if root == home or os.path.basename(root).lower() in DANGER or re.match(r"^[A-Za-z]:\\?$", root) or root == "/":
        r.add(FAIL, S, f"'{root}'는 전용 작업 폴더가 아님 — 빈 폴더(예: C:\\dev\\codex-study)를 만들어 그 안에서 codex 실행")
    else:
        r.add(OK, S, f"작업 폴더: {root}")
    (r.add(OK, S, "Git 저장소 — /review·되돌리기에 필요") if os.path.isdir(os.path.join(root, ".git"))
     else r.add(WARN, S, "Git 저장소가 아님 — 'git init' 후 첫 커밋(코덱스에게 시켜도 됨)"))

    S = "2. AGENTS.md"
    names = set(os.listdir(root))
    singular = sorted(n for n in names if n.lower() == "agent.md")
    case_var = sorted(n for n in names if n.lower() == "agents.md" and n != "AGENTS.md")
    if "AGENTS.md" in names:
        size = os.path.getsize(os.path.join(root, "AGENTS.md"))
        n = len(read(os.path.join(root, "AGENTS.md")).splitlines())
        if size > LIMIT:
            r.add(FAIL, S, f"AGENTS.md {size:,}바이트 — 기본 한도 32KiB를 넘어 뒷부분이 안 읽힘")
        elif n > 150:
            r.add(WARN, S, f"AGENTS.md {n}줄 — 매번 통째로 읽히니 짧게, 절차는 스킬로")
        else:
            r.add(OK, S, f"AGENTS.md {n}줄 · {size:,}바이트")
    else:
        r.add(WARN, S, "AGENTS.md 없음 — /init 으로 만들거나 키트의 AGENTS.md 복사")
    if singular:
        r.add(FAIL, S, f"{', '.join(singular)} — 이름이 달라 Codex가 읽지 않음. 정확히 'AGENTS.md'(복수형·대문자)로")
    if case_var:
        r.add(WARN, S, f"{', '.join(case_var)} — 대소문자가 다름. Windows에선 읽혀도 macOS·Linux·Git 저장소에서 어긋나니 'AGENTS.md'로")
    g = os.path.join(codex_home, "AGENTS.md")
    if os.path.isfile(g):
        r.add(OK, S, f"전역 지침 {g} 있음(모든 프로젝트에 먼저 붙음 — 짧게)")

    S = "3. 스킬"
    sk = os.path.join(root, ".agents", "skills")
    loose = [n for n in names if re.match(r"(?i)^skill[-_].*\.md$", n)]
    if loose:
        r.add(WARN, S, f"낱장 스킬 파일 {loose} — 스킬은 .agents/skills/<이름>/SKILL.md 폴더여야 인식됨")
    if os.path.isdir(sk):
        for d in sorted(os.listdir(sk)):
            p = os.path.join(sk, d)
            if os.path.isfile(p) and d.lower().endswith(".md"):
                r.add(WARN, S, f"{d}: 폴더가 아닌 낱장 — {os.path.splitext(d)[0]}/SKILL.md로 옮기기")
                continue
            if not os.path.isdir(p):
                continue
            md = os.path.join(p, "SKILL.md")
            if not os.path.isfile(md):
                r.add(FAIL, S, f"{d}: SKILL.md 없음(파일 이름은 대문자 SKILL.md)")
                continue
            fm = frontmatter(read(md)) or {}
            nm, ds = fm.get("name", ""), fm.get("description", "")
            if not NAME_RE.match(nm or "") or nm != d:
                r.add(FAIL, S, f"{d}: name '{nm}' — 소문자·하이픈, 폴더 이름과 같게")
            elif not ds:
                r.add(FAIL, S, f"{d}: description 없음 — 무엇을 + 언제(…할 때 사용)")
            else:
                r.add(OK, S, f"{d}: 머리말 정상 ($ 또는 /skills로 확인)")
    elif not loose:
        r.add(OK, S, ".agents/skills 없음(스킬을 쓰면 여기에)")

    S = "4. 설정(config.toml)"
    user_cfg = os.path.join(codex_home, "config.toml")
    proj_cfg = os.path.join(root, ".codex", "config.toml")
    if os.path.isfile(user_cfg):
        check_config(user_cfg, r, S)
    else:
        r.add(OK, S, f"사용자 설정 없음({user_cfg}) — 기본값 사용")
    if os.path.isfile(proj_cfg):
        check_config(proj_cfg, r, S, project=True)
        r.add(OK, S, "프로젝트 .codex/config.toml은 이 폴더를 '신뢰'했을 때만 읽힘")

    S = "5. 비밀값"
    gi = read(os.path.join(root, ".gitignore")) if os.path.isfile(os.path.join(root, ".gitignore")) else ""
    has_env_rule = bool(re.search(r"(?m)^\s*\.env(\s|$|\*)", gi))
    if os.path.isfile(os.path.join(root, ".env")) and not has_env_rule:
        r.add(FAIL, S, ".env가 .gitignore에 없음 — 올리면 키가 공개됨")
    elif has_env_rule:
        r.add(OK, S, ".gitignore에 .env 있음")
    else:
        r.add(WARN, S, ".gitignore에 .env 규칙 없음 — 미리 넣어 두기")
    return r


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Codex CLI 작업 폴더·설정 점검")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--codex-home", default=os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex"))
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    r = check(a.root, a.codex_home)
    t = r.text(os.path.abspath(a.root))
    print(t)
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as f:
            f.write(t + "\n")
    return r.code


if __name__ == "__main__":
    sys.exit(main())
