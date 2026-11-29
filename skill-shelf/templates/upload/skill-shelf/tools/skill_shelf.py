#!/usr/bin/env python3
"""skill_shelf.py — 흩어진 스킬 점검·정리·격리·이사 (표준 라이브러리만)

에이전트 스킬은 내 PC의 여러 '서랍'(폴더)에 흩어져 쌓입니다. 이 도구는 그 서랍들을 한 번에 열어
중복·충돌·구조 오류를 찾고, 프로젝트로 격리하거나 다른 에이전트 서랍으로 옮기는 일을 돕습니다.
바꾸는 명령(fix-nesting·isolate·migrate)은 기본이 '미리보기'이고 --apply를 줘야 실행합니다.
지우지 않고 ~/.skill-archive/ 에 백업한 뒤 옮깁니다.

  audit        모든 서랍 점검: 같은 이름·다른 내용(충돌), 같은 내용 여러 벌, 비슷한 설명(중복 후보),
               폴더 이중 중첩·SKILL.md 누락·설명 길이, 에이전트별 '항상 올라가는 목록' 크기 추정
  fix-nesting  my-skill/my-skill/SKILL.md 처럼 한 겹 더 들어간 폴더를 펴기
  isolate      전역 스킬을 이 프로젝트로 옮겨 격리(.agents/skills 원본 + .claude/skills 사본)
  migrate      스킬 하나를 다른 에이전트 서랍으로 복사(claude · agents(Codex 공식) · codex · gemini · project)

사용 예:
  python tools/skill_shelf.py audit --project . --report work/skill-audit.md
  python tools/skill_shelf.py fix-nesting ~/.claude/skills/my-skill            # 미리보기
  python tools/skill_shelf.py isolate claim-chart --project . --apply
  python tools/skill_shelf.py migrate ~/.claude/skills/claim-chart --to agents --apply
종료 코드(audit): 0 이상 없음 · 1 정리 권장 · 2 오류(충돌·구조 문제)
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys

CLAUDE_AI_DESC = 200        # claude.ai 업로드 설명 상한
CLAUDE_CODE_LIST = 1536     # Claude Code 목록에서 설명이 잘리는 길이
CODEX_LIST_CHARS = 8000     # Codex 초기 목록 예산(창 크기를 모를 때)
BODY_LINES = 500            # SKILL.md 권장 최대 줄 수
SIMILAR = 0.5               # 설명 유사도(자카드) 경고 기준
STOP = set("the a an and or to of for in on with when use using 사용 할 때 하는 및 등 위한 하고 에서 으로 를 을 이 가".split())


def home_dir(home=None):
    return home or os.path.expanduser("~")


def locations(project=None, home=None):
    """(서랍 이름, 경로, 읽는 에이전트 집합, 종류) 목록"""
    h = home_dir(home)
    locs = [
        ("Claude Code 전역", os.path.join(h, ".claude", "skills"), {"claude"}, "global"),
        ("claude.ai 동기화(읽기 전용)", os.path.join(h, ".claude", "skills", "synced"), {"claude"}, "synced"),
        ("공용 전역 ~/.agents (Codex 공식)", os.path.join(h, ".agents", "skills"), {"codex"}, "global"),
        ("Codex 옛 위치 ~/.codex", os.path.join(h, ".codex", "skills"), {"codex"}, "global"),
        ("Antigravity 전역", os.path.join(h, ".gemini", "config", "skills"), {"antigravity"}, "global"),
        ("Antigravity·Gemini 기타", os.path.join(h, ".gemini", "skills"), {"antigravity"}, "global"),
        ("Antigravity 옛 위치", os.path.join(h, ".gemini", "antigravity", "skills"), {"antigravity"}, "global"),
    ]
    if project:
        p = os.path.abspath(project)
        locs += [
            ("프로젝트 .agents (Codex·Antigravity)", os.path.join(p, ".agents", "skills"), {"codex", "antigravity"}, "project"),
            ("프로젝트 .claude (Claude Code)", os.path.join(p, ".claude", "skills"), {"claude"}, "project"),
        ]
    return locs


def parse_frontmatter(text):
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end < 0:
        return None, text
    meta, key = {}, None
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            meta[key] = "" if val in (">", "|", ">-", "|-") else val.strip("'\"")
        elif key and line.startswith((" ", "\t")) and line.strip():
            meta[key] = (meta[key] + " " + line.strip()).strip()
    return meta, text[end + 4:]


def tree_hash(folder):
    h = hashlib.sha256()
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".git"))
        for f in sorted(files):
            if f.endswith(".pyc") or f == ".DS_Store":
                continue
            p = os.path.join(base, f)
            h.update(os.path.relpath(p, folder).replace("\\", "/").encode())
            with open(p, "rb") as fh:
                h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def est_tokens(text):
    """아주 거친 토큰 추정: 영문·숫자 약 4자=1토큰, 한글 등은 약 1.5자=1토큰."""
    ascii_n = sum(1 for c in text if ord(c) < 128)
    return round(ascii_n / 4 + (len(text) - ascii_n) / 1.5)


def nested_skill(folder):
    """my-skill/my-skill/SKILL.md 형태면 안쪽 폴더 경로를 돌려준다."""
    if os.path.isfile(os.path.join(folder, "SKILL.md")):
        return None
    try:
        subs = [d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))]
    except OSError:
        return None
    for d in subs:
        if os.path.isfile(os.path.join(folder, d, "SKILL.md")):
            return os.path.join(folder, d)
    return None


def scan(project=None, home=None):
    skills, problems = [], []
    for label, loc, agents, kind in locations(project, home):
        if not os.path.isdir(loc):
            continue
        for name in sorted(os.listdir(loc)):
            folder = os.path.join(loc, name)
            if not os.path.isdir(folder) or name.startswith("."):
                continue
            if kind == "global" and label.startswith("Claude Code") and name == "synced":
                continue
            item = {"folder": name, "where": label, "kind": kind, "agents": sorted(agents), "path": folder}
            inner = nested_skill(folder)
            if inner:
                problems.append({"level": "FAIL", "path": folder,
                                 "msg": f"폴더가 한 겹 더 들어가 있어 인식되지 않습니다: {name}/{os.path.basename(inner)}/SKILL.md",
                                 "fix": f"python tools/skill_shelf.py fix-nesting \"{folder}\" --apply"})
                continue
            sk = os.path.join(folder, "SKILL.md")
            if not os.path.isfile(sk):
                problems.append({"level": "WARN", "path": folder, "msg": f"SKILL.md가 없는 폴더: {name}", "fix": "스킬이 아니면 서랍 밖으로 옮기세요."})
                continue
            with open(sk, encoding="utf-8", errors="replace") as f:
                text = f.read()
            meta, body = parse_frontmatter(text)
            if meta is None:
                problems.append({"level": "FAIL", "path": folder, "msg": f"{name}: 머리말(--- name/description ---)이 없습니다", "fix": "맨 위에 머리말을 넣으세요."})
                meta = {}
            desc = meta.get("description", "")
            item.update(name=meta.get("name") or name, desc=desc, hash=tree_hash(folder), body_lines=body.count("\n"))
            item["list_chars"] = len(item["name"]) + len(desc)
            if not desc:
                problems.append({"level": "FAIL", "path": folder, "msg": f"{name}: description이 비어 있어 에이전트가 언제 쓸지 모릅니다", "fix": "'…할 때 사용' 한 문장을 넣으세요."})
            elif len(desc) > CLAUDE_CODE_LIST:
                problems.append({"level": "WARN", "path": folder, "msg": f"{name}: 설명 {len(desc)}자 — Claude Code 목록에서 {CLAUDE_CODE_LIST}자 이후 잘림", "fix": "핵심 용도를 앞에 두고 줄이세요."})
            elif len(desc) > CLAUDE_AI_DESC and kind != "synced":
                problems.append({"level": "INFO", "path": folder, "msg": f"{name}: 설명 {len(desc)}자 — claude.ai에 올리려면 {CLAUDE_AI_DESC}자 이하", "fix": ""})
            if item["body_lines"] > BODY_LINES:
                problems.append({"level": "INFO", "path": folder, "msg": f"{name}: 본문 {item['body_lines']}줄 — 불러올 때 작업대를 크게 차지", "fix": f"{BODY_LINES}줄 안쪽으로, 긴 참고자료는 references/로."})
            if meta.get("name") and meta["name"] != name and kind != "synced":
                problems.append({"level": "INFO", "path": folder, "msg": f"폴더 '{name}'과 name '{meta['name']}'이 다릅니다", "fix": "같게 맞추면 헷갈리지 않습니다."})
            skills.append(item)
    return skills, problems


def words(text):
    toks = re.findall(r"[0-9A-Za-z]+|[가-힣]+", text.lower())
    return {t for t in toks if t not in STOP and len(t) > 1}


def jaccard(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B) if A and B else 0.0


def analyze(skills, problems):
    findings = list(problems)
    by_name = {}
    for s in skills:
        by_name.setdefault(s["name"], []).append(s)
    for name, group in sorted(by_name.items()):
        if len(group) < 2:
            continue
        hashes = {s["hash"] for s in group}
        where = " / ".join(s["where"] for s in group)
        if len(hashes) > 1:
            msg = f"'{name}' — 같은 이름, 다른 내용 {len(group)}벌: {where}"
            claude_global = [s for s in group if s["where"].startswith("Claude Code 전역")]
            claude_proj = [s for s in group if s["where"].startswith("프로젝트 .claude")]
            fix = "하나로 합치고 나머지는 지우거나 이름을 바꾸세요(diff로 차이 확인)."
            if claude_global and claude_proj:
                msg += " — Claude Code는 전역(개인)이 프로젝트보다 우선하므로 프로젝트 쪽이 가려집니다"
                fix = f"전역 쪽을 프로젝트로 격리: python tools/skill_shelf.py isolate {name} --project . --apply"
            findings.append({"level": "FAIL", "path": name, "msg": msg, "fix": fix})
        else:
            agents = sorted({a for s in group for a in s["agents"]})
            findings.append({"level": "INFO", "path": name, "msg": f"'{name}' — 같은 내용 {len(group)}벌({where})",
                             "fix": "에이전트마다 필요해서 둔 사본이면 정상. 원본 하나를 정하고 고칠 때 함께 맞추세요." + ("" if len(agents) > 1 else " 같은 에이전트가 두 번 읽는 위치면 하나는 정리.")})
    seen = set()
    uniq = {}
    for s in skills:
        uniq.setdefault(s["name"], s)
    names = sorted(uniq)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sim = jaccard(uniq[a]["desc"], uniq[b]["desc"])
            if sim >= SIMILAR and (a, b) not in seen:
                seen.add((a, b))
                findings.append({"level": "WARN", "path": f"{a} ~ {b}",
                                 "msg": f"설명이 비슷합니다(유사도 {sim:.2f}) — 에이전트가 엉뚱한 쪽을 고를 수 있음",
                                 "fix": "하나로 합치거나, 설명 첫머리에 서로 다른 용도(대상·상황)를 분명히 쓰세요."})
    return findings


def budgets(skills, project=None):
    out = {}
    for agent in ("claude", "codex", "antigravity"):
        vis = [s for s in skills if agent in s["agents"]]
        names = {}
        for s in vis:
            names.setdefault(s["name"], s)
        chars = sum(s["list_chars"] for s in names.values())
        text = " ".join(s["name"] + " " + s["desc"] for s in names.values())
        out[agent] = {"skills": len(names), "list_chars": chars, "est_tokens": est_tokens(text)}
    if project:
        mem = 0
        for f in ("CLAUDE.md", "AGENTS.md"):
            p = os.path.join(project, f)
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    mem += est_tokens(fh.read())
        out["instructions_tokens"] = mem
    return out


LEVEL = {"FAIL": "실패", "WARN": "경고", "INFO": "참고"}


def audit_report(skills, findings, bud, project=None):
    lines = ["# 스킬 서랍 점검 결과", ""]
    lines.append(f"- 찾은 스킬 {len(skills)}개 (이름 기준 {len({s['name'] for s in skills})}종)")
    if project:
        lines.append(f"- 프로젝트: `{os.path.abspath(project)}`")
    lines += ["", "## 에이전트별 '항상 올라가는 목록' (추정)", "",
              "| 에이전트 | 보이는 스킬 | 이름+설명 글자 수 | 토큰 추정 |", "|---|---|---|---|"]
    for a, lab in (("claude", "Claude Code"), ("codex", "Codex"), ("antigravity", "Antigravity")):
        b = bud[a]
        note = " ⚠ Codex 기본 예산(8,000자) 초과 — 일부 스킬이 목록에서 빠질 수 있음" if a == "codex" and b["list_chars"] > CODEX_LIST_CHARS else ""
        lines.append(f"| {lab} | {b['skills']} | {b['list_chars']:,} | 약 {b['est_tokens']:,}{note} |")
    if "instructions_tokens" in bud:
        lines.append(f"\n- 프로젝트 지침(CLAUDE.md·AGENTS.md) 토큰 추정: 약 {bud['instructions_tokens']:,} — 대화를 시작할 때마다 작업대에 먼저 올라갑니다.")
    lines += ["", "## 발견 사항", "", "| 수준 | 대상 | 내용 | 조치 |", "|---|---|---|---|"]
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    for f in sorted(findings, key=lambda x: order[x["level"]]):
        cells = [LEVEL[f["level"]], f["path"], f["msg"], f["fix"]]
        lines.append("| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |")
    if not findings:
        lines.append("| 정상 | — | 문제 없음 | — |")
    lines += ["", "## 스킬 목록", "", "| 이름 | 서랍 | 설명(앞부분) |", "|---|---|---|"]
    for s in sorted(skills, key=lambda x: (x["name"], x["where"])):
        lines.append(f"| {s['name']} | {s['where']} | {s['desc'][:60].replace('|', '/')} |")
    lines.append("")
    lines.append("※ 토큰 수는 글자 수로 어림한 값입니다. 정확한 값은 Claude Code의 /context·/skill-doctor, Codex의 /status로 확인하세요.")
    return "\n".join(lines) + "\n"


def archive_copy(src, home=None):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(home_dir(home), ".skill-archive", stamp, os.path.basename(os.path.normpath(src)))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copytree(src, dst)
    return dst


def fix_nesting(folder, apply=False, home=None):
    inner = nested_skill(folder)
    if not inner:
        return None, "이중 중첩이 아닙니다(그대로 두면 됩니다)."
    plan = f"{inner} 안의 내용을 {folder} 로 한 칸 올립니다."
    if not apply:
        return plan, "미리보기 — 실행하려면 --apply"
    backup = archive_copy(folder, home)
    tmp = folder + ".__flatten__"
    shutil.move(inner, tmp)
    for leftover in os.listdir(folder):
        src = os.path.join(folder, leftover)
        dst = os.path.join(tmp, leftover)
        if os.path.exists(dst):
            dst = os.path.join(tmp, "_leftover_" + leftover)
        shutil.move(src, dst)
    os.rmdir(folder)
    shutil.move(tmp, folder)
    return plan, f"완료 — 백업: {backup}"


def find_global(name, home=None):
    for label, loc, _a, kind in locations(None, home):
        if kind != "global":
            continue
        p = os.path.join(loc, name)
        if os.path.isfile(os.path.join(p, "SKILL.md")):
            return label, p
    return None, None


def isolate(name, project, apply=False, home=None, keep_global=False):
    label, src = find_global(name, home)
    if not src:
        return None, f"전역 서랍에서 '{name}'을 찾지 못했습니다."
    p = os.path.abspath(project)
    a_dst = os.path.join(p, ".agents", "skills", name)
    c_dst = os.path.join(p, ".claude", "skills", name)
    others = [l for l, loc, _x, k in locations(None, home) if k == "global" and l != label
              and os.path.isfile(os.path.join(loc, name, "SKILL.md"))]
    plan = [f"원본: {src} ({label})", f"→ {a_dst} (Codex·Antigravity)", f"→ {c_dst} (Claude Code 사본)",
            "→ 전역 원본은 " + ("그대로 둠" if keep_global else "~/.skill-archive/ 에 백업 후 전역 서랍에서 뺌")]
    if others:
        plan.append("※ 다른 전역 서랍에도 같은 이름이 있습니다: " + ", ".join(others) + " — 함께 정리할지 확인하세요")
    if not apply:
        return plan, "미리보기 — 실행하려면 --apply"
    for dst in (a_dst, c_dst):
        if os.path.exists(dst):
            return plan, f"중단: 이미 있습니다 {dst} (먼저 차이를 확인하세요)"
    shutil.copytree(src, a_dst)
    shutil.copytree(src, c_dst)
    msg = "완료"
    if not keep_global:
        backup = archive_copy(src, home)
        shutil.rmtree(src)
        msg += f" — 전역 원본 백업: {backup}"
    return plan, msg


def target_dir(to, name, project=None, home=None):
    h = home_dir(home)
    table = {"claude": os.path.join(h, ".claude", "skills"),
             "agents": os.path.join(h, ".agents", "skills"),
             "codex": os.path.join(h, ".codex", "skills"),
             "gemini": os.path.join(h, ".gemini", "config", "skills")}
    if to == "project":
        if not project:
            raise ValueError("--to project 에는 --project 가 필요합니다")
        return [os.path.join(os.path.abspath(project), ".agents", "skills", name),
                os.path.join(os.path.abspath(project), ".claude", "skills", name)]
    if to not in table:
        raise ValueError("--to 는 claude · agents · codex · gemini · project 중 하나")
    return [os.path.join(table[to], name)]


def migrate(src, to, project=None, apply=False, home=None, force=False):
    src = os.path.abspath(os.path.expanduser(src))
    inner = nested_skill(src)
    if inner:
        src = inner
    if not os.path.isfile(os.path.join(src, "SKILL.md")):
        return None, "SKILL.md가 없는 폴더입니다."
    name = os.path.basename(os.path.normpath(src))
    dsts = target_dir(to, name, project, home)
    plan = [f"원본: {src}" + (" (한 겹 들어간 폴더를 자동으로 폈음)" if inner else "")] + [f"→ {d}" for d in dsts]
    if to == "codex":
        plan.append("※ Codex 공식 사용자 위치는 ~/.agents/skills 입니다(--to agents 권장). ~/.codex/skills는 일부 설치 도구만 씁니다.")
    if not apply:
        return plan, "미리보기 — 실행하려면 --apply"
    for d in dsts:
        if os.path.exists(d):
            if tree_hash(d) == tree_hash(src):
                continue
            if not force:
                return plan, f"중단: 내용이 다른 같은 이름이 있습니다 {d} (--force 로 덮어쓰기, 기존 것은 백업)"
            archive_copy(d, home)
            shutil.rmtree(d)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return plan, "완료 — 새 대화(또는 /skills reload)에서 보입니다"


def main(argv=None):
    ap = argparse.ArgumentParser(description="스킬 서랍 점검·정리·격리·이사")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("audit"); p.add_argument("--project"); p.add_argument("--report"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("fix-nesting"); p.add_argument("folder"); p.add_argument("--apply", action="store_true")
    p = sub.add_parser("isolate"); p.add_argument("name"); p.add_argument("--project", default=".")
    p.add_argument("--apply", action="store_true"); p.add_argument("--keep-global", action="store_true")
    p = sub.add_parser("migrate"); p.add_argument("src"); p.add_argument("--to", required=True)
    p.add_argument("--project"); p.add_argument("--apply", action="store_true"); p.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "audit":
        skills, problems = scan(a.project)
        findings = analyze(skills, problems)
        bud = budgets(skills, os.path.abspath(a.project) if a.project else None)
        if a.json:
            print(json.dumps({"skills": skills, "findings": findings, "budgets": bud}, ensure_ascii=False, indent=2))
        else:
            rep = audit_report(skills, findings, bud, a.project)
            print(rep)
            if a.report:
                os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
                with open(a.report, "w", encoding="utf-8") as f:
                    f.write(rep)
        lv = {f["level"] for f in findings}
        return 2 if "FAIL" in lv else 1 if "WARN" in lv else 0
    if a.cmd == "fix-nesting":
        plan, msg = fix_nesting(os.path.expanduser(a.folder), a.apply)
        if plan:
            print(plan)
        print(msg)
        return 0
    if a.cmd == "isolate":
        plan, msg = isolate(a.name, a.project, a.apply, keep_global=a.keep_global)
        for line in plan or []:
            print(line)
        print(msg)
        return 0 if plan and not msg.startswith("중단") else 2
    if a.cmd == "migrate":
        try:
            plan, msg = migrate(a.src, a.to, a.project, a.apply, force=a.force)
        except ValueError as e:
            print("오류: " + str(e)); return 2
        for line in plan or []:
            print(line)
        print(msg)
        return 0 if plan and not msg.startswith("중단") else 2
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
