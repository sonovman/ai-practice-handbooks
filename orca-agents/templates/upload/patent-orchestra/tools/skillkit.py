#!/usr/bin/env python3
"""skillkit.py — 스킬 목록·검사·변환·동기화·묶음 (표준 라이브러리만)

Orca에서 Claude Code·Codex·Antigravity가 같은 스킬을 쓰도록 정리합니다.
  list     : 프로젝트·전역 스킬 위치를 모두 훑어 목록과 중복을 보여 줌
  lint     : SKILL.md 형식 검사(이름·설명·참조 파일)
  new      : Claude 앱·ChatGPT 프로젝트 지침(텍스트)을 SKILL.md 스킬 폴더로 변환
  sync     : .agents/skills(원본) → .claude/skills(Claude Code용 사본) 맞추기
  import   : 전역 스킬(~/.claude/skills 등)을 이 프로젝트 .agents/skills로 가져오기(격리)
  bundle   : 웹 앱 업로드용 ZIP 두 가지(폴더 최상위 / SKILL.md 최상위)

사용 예:
  python tools/skillkit.py list
  python tools/skillkit.py lint .agents/skills/patent-orchestra
  python tools/skillkit.py new --name claim-review --from inbox/claude-project-instructions.md --knowledge inbox/guide.pdf
  python tools/skillkit.py sync            # --check 를 주면 바꾸지 않고 차이만
  python tools/skillkit.py import ~/.claude/skills/claim-chart
  python tools/skillkit.py bundle .agents/skills/claim-review --out work/upload
"""
import argparse
import filecmp
import os
import re
import shutil
import sys
import zipfile

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DESC_LIMIT = 1024          # Agent Skills 규격 최대
DESC_ADVISED = 200         # 목록에서 잘리지 않도록 권장(이 핸드북의 기준)


def user_locations(home=None):
    h = home or os.path.expanduser("~")
    return [
        ("Claude Code 전역", os.path.join(h, ".claude", "skills")),
        ("Codex 전역", os.path.join(h, ".codex", "skills")),
        ("공용 전역(.agents)", os.path.join(h, ".agents", "skills")),
        ("Gemini·Antigravity 전역", os.path.join(h, ".gemini", "skills")),
    ]


def project_locations(project):
    return [
        ("프로젝트 공용(.agents) — Codex·Antigravity", os.path.join(project, ".agents", "skills")),
        ("프로젝트 Claude Code(.claude)", os.path.join(project, ".claude", "skills")),
    ]


def parse_frontmatter(text):
    """--- 로 둘러싼 머리말에서 name/description만 읽는다. (meta, body, 오류)"""
    if not text.startswith("---"):
        return {}, text, "맨 위에 --- 로 시작하는 머리말(frontmatter)이 없습니다"
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text, "머리말을 닫는 --- 가 없습니다"
    head, body = text[3:end], text[end + 4:]
    meta, key = {}, None
    for line in head.splitlines():
        if not line.strip():
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val in (">", "|", ">-", "|-"):
                val = ""
            meta[key] = val.strip("'\"")
        elif key and line.startswith((" ", "\t")):
            meta[key] = (meta[key] + " " + line.strip()).strip()
    return meta, body, None


def read_skill(skill_dir):
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def lint(skill_dir):
    """문제 목록 [(수준, 메시지)] — 수준: FAIL/WARN"""
    probs = []
    text = read_skill(skill_dir)
    folder = os.path.basename(os.path.normpath(skill_dir))
    if text is None:
        return [("FAIL", "SKILL.md가 없습니다(스킬 폴더 바로 아래에 있어야 함)")]
    meta, body, err = parse_frontmatter(text)
    if err:
        return [("FAIL", err)]
    name, desc = meta.get("name", ""), meta.get("description", "")
    if not name:
        probs.append(("FAIL", "name이 없습니다"))
    else:
        if not NAME_RE.match(name) or len(name) > 64:
            probs.append(("FAIL", f"name '{name}' — 영문 소문자·숫자·하이픈, 64자 이내"))
        if name != folder:
            probs.append(("WARN", f"name '{name}'과 폴더 이름 '{folder}'이 다릅니다(같게 맞추세요)"))
        if "claude" in name or "anthropic" in name:
            probs.append(("WARN", "name에 claude/anthropic을 넣으면 일부 앱에서 올리기가 거절됩니다"))
    if not desc:
        probs.append(("FAIL", "description이 없습니다(언제 쓰는 스킬인지 한 문장)"))
    else:
        if len(desc) > DESC_LIMIT:
            probs.append(("FAIL", f"description {len(desc)}자 — {DESC_LIMIT}자 이하"))
        elif len(desc) > DESC_ADVISED:
            probs.append(("WARN", f"description {len(desc)}자 — {DESC_ADVISED}자 안쪽을 권장(목록에서 잘림)"))
        if "<" in desc or ">" in desc:
            probs.append(("FAIL", "description에 < > 를 쓸 수 없습니다"))
    if len(body.strip()) < 20:
        probs.append(("WARN", "본문(지침)이 거의 비어 있습니다"))
    for ref in re.findall(r"\]\(([^)#\s]+)\)", body) + re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", body):
        if "://" in ref:
            continue
        if not os.path.exists(os.path.join(skill_dir, ref)):
            probs.append(("WARN", f"본문이 가리키는 파일이 없습니다: {ref}"))
    return probs


def list_skills(project, home=None):
    rows = []
    for label, loc in project_locations(project) + user_locations(home):
        if not os.path.isdir(loc):
            continue
        for name in sorted(os.listdir(loc)):
            d = os.path.join(loc, name)
            if not os.path.isdir(d) or name.startswith("."):
                continue
            text = read_skill(d)
            if text is None:
                rows.append({"name": name, "where": label, "path": d, "desc": "(SKILL.md 없음)", "ok": False})
                continue
            meta, _b, err = parse_frontmatter(text)
            rows.append({"name": meta.get("name") or name, "where": label, "path": d,
                         "desc": (meta.get("description") or err or "")[:90], "ok": err is None})
    return rows


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s)[:64].strip("-")


def first_heading(text):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def first_sentence(text, limit=DESC_ADVISED):
    """머리글(#)을 건너뛰고 첫 번째 '문장 줄'을 설명으로 쓴다. 없으면 머리글."""
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        s = line.strip().lstrip(">*-• ").strip()
        if len(s) >= 8:
            s = s.replace("<", "").replace(">", "")
            return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"
    for line in text.splitlines():
        s = line.strip().lstrip("#>*-• ").strip()
        if len(s) >= 8:
            s = s.replace("<", "").replace(">", "")
            return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"
    return ""


def new_skill(name, source_text, dest_root, description=None, knowledge=None, title=None, force=False):
    slug = slugify(name)
    if not slug or not NAME_RE.match(slug):
        raise ValueError("스킬 이름은 영문으로 지어 주세요(예: claim-review)")
    target = os.path.join(dest_root, slug)
    if os.path.exists(target) and not force:
        raise FileExistsError(f"이미 있습니다: {target} (--force로 덮어쓰기)")
    os.makedirs(os.path.join(target, "references"), exist_ok=True)
    desc = (description or first_sentence(source_text) or f"{slug} 작업을 할 때 사용").replace("\n", " ")
    desc = desc.replace("<", "").replace(">", "")
    if len(desc) > DESC_ADVISED:
        desc = desc[: DESC_ADVISED - 1].rstrip() + "…"
    refs = []
    for k in knowledge or []:
        if not os.path.isfile(k):
            raise FileNotFoundError(k)
        dst = os.path.join(target, "references", os.path.basename(k))
        shutil.copy2(k, dst)
        refs.append(os.path.basename(k))
    lines = ["---", f"name: {slug}", f"description: {desc}", "---", "",
             f"# {title or first_heading(source_text) or slug}", "",
             "> 웹/앱(Claude 프로젝트·ChatGPT 프로젝트 등)의 지침을 로컬 스킬로 옮긴 것입니다.",
             "> 옮긴 뒤에는 이 파일이 원본입니다. 고칠 때는 여기서 고치고 `skillkit.py sync`로 사본을 맞추세요.", "",
             "## 지침", "", source_text.strip(), ""]
    if refs:
        lines += ["## 지식 파일", "", "필요할 때만 아래 파일을 읽는다(처음부터 전부 읽지 않음).", ""]
        lines += [f"- [{r}](references/{r})" for r in refs] + [""]
    lines += ["## 결과 보고", "", "- 결론 → 근거 → 확인하지 못한 것 순서로 짧게 보고한다.",
              "- 판단이 필요한 지점은 멈추고 사람에게 묻는다.", ""]
    with open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    if not refs:
        os.rmdir(os.path.join(target, "references"))
    return target


def _tree_equal(a, b):
    if not os.path.isdir(b):
        return False
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.funny_files:
        return False
    _m, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    if mismatch or errors:
        return False
    return all(_tree_equal(os.path.join(a, d), os.path.join(b, d)) for d in cmp.common_dirs)


def sync(project, check_only=False):
    """.agents/skills/* → .claude/skills/* 복사(Windows에서 심볼릭 링크는 권한이 필요해 복사 사용).
    반환: {"added": [...], "updated": [...], "same": [...], "orphan": [...]}"""
    src = os.path.join(project, ".agents", "skills")
    dst = os.path.join(project, ".claude", "skills")
    out = {"added": [], "updated": [], "same": [], "orphan": []}
    if not os.path.isdir(src):
        return out
    names = [n for n in sorted(os.listdir(src)) if os.path.isfile(os.path.join(src, n, "SKILL.md"))]
    for n in names:
        a, b = os.path.join(src, n), os.path.join(dst, n)
        if not os.path.exists(b):
            out["added"].append(n)
        elif _tree_equal(a, b):
            out["same"].append(n)
            continue
        else:
            out["updated"].append(n)
        if not check_only:
            if os.path.exists(b):
                shutil.rmtree(b)
            os.makedirs(dst, exist_ok=True)
            shutil.copytree(a, b)
    if os.path.isdir(dst):
        out["orphan"] = [n for n in sorted(os.listdir(dst))
                         if os.path.isdir(os.path.join(dst, n)) and n not in names]
    return out


def import_skill(src_dir, project, force=False):
    text = read_skill(src_dir)
    if text is None:
        raise FileNotFoundError("SKILL.md가 없는 폴더입니다: " + src_dir)
    name = os.path.basename(os.path.normpath(src_dir))
    dst = os.path.join(project, ".agents", "skills", name)
    if os.path.exists(dst) and not force:
        raise FileExistsError(f"이미 있습니다: {dst} (--force로 덮어쓰기)")
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src_dir, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    return dst


def bundle(skill_dir, out_dir):
    name = os.path.basename(os.path.normpath(skill_dir))
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for flat in (False, True):
        zp = os.path.join(out_dir, f"{name}{'-flat' if flat else ''}.zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(skill_dir):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for f in sorted(files):
                    p = os.path.join(base, f)
                    rel = os.path.relpath(p, skill_dir)
                    z.write(p, rel if flat else os.path.join(name, rel))
        paths.append(zp)
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description="스킬 목록·검사·변환·동기화·묶음")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("--project", default=".")
    p = sub.add_parser("lint"); p.add_argument("skill_dirs", nargs="+")
    p = sub.add_parser("new")
    p.add_argument("--name", required=True); p.add_argument("--from", dest="src", required=True)
    p.add_argument("--description"); p.add_argument("--title")
    p.add_argument("--knowledge", nargs="*", default=[])
    p.add_argument("--dest", default=os.path.join(".agents", "skills")); p.add_argument("--force", action="store_true")
    p = sub.add_parser("sync"); p.add_argument("--project", default="."); p.add_argument("--check", action="store_true")
    p = sub.add_parser("import"); p.add_argument("src"); p.add_argument("--project", default=".")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("bundle"); p.add_argument("skill_dir"); p.add_argument("--out", default=os.path.join("work", "upload"))
    a = ap.parse_args(argv)

    if a.cmd == "list":
        rows = list_skills(os.path.abspath(a.project))
        if not rows:
            print("찾은 스킬이 없습니다.")
            return 0
        proj = os.path.abspath(a.project)
        a_dir = os.path.join(proj, ".agents", "skills")
        c_dir = os.path.join(proj, ".claude", "skills")

        def is_mirror(r):
            return (os.path.dirname(r["path"]) == c_dir
                    and _tree_equal(os.path.join(a_dir, os.path.basename(r["path"])), r["path"]))
        seen = {}
        for r in rows:
            if not is_mirror(r):
                seen.setdefault(r["name"], []).append(r["where"])
        for r in rows:
            if is_mirror(r):
                mark = "  (Claude Code용 사본 — 원본과 같음)"
            else:
                mark = " ⚠중복" if len(seen[r["name"]]) > 1 else ""
            print(f"- {r['name']}{mark}  [{r['where']}]  {r['desc']}")
        dups = [n for n, w in seen.items() if len(w) > 1]
        if dups:
            print("\n※ 같은 이름이 여러 곳에 있습니다: " + ", ".join(dups) +
                  " — 프로젝트 것과 전역 것이 다르면 에이전트가 엉뚱한 쪽을 쓸 수 있습니다.")
        return 0
    if a.cmd == "lint":
        worst = 0
        for d in a.skill_dirs:
            probs = lint(d)
            print(f"[{d}] " + ("이상 없음" if not probs else f"{len(probs)}건"))
            for lv, msg in probs:
                print(f"   {'실패' if lv == 'FAIL' else '경고'}: {msg}")
                worst = max(worst, 2 if lv == "FAIL" else 1)
        return worst
    if a.cmd == "new":
        with open(a.src, encoding="utf-8", errors="replace") as f:
            text = f.read()
        try:
            t = new_skill(a.name, text, a.dest, a.description, a.knowledge, a.title, a.force)
        except (ValueError, FileExistsError, FileNotFoundError) as e:
            print("오류: " + str(e)); return 2
        print("만들었습니다: " + t)
        for lv, msg in lint(t):
            print(f"   {'실패' if lv == 'FAIL' else '경고'}: {msg}")
        print("다음: description을 '…할 때 사용' 형태로 다듬고(에이전트가 이 문장을 보고 스킬을 고름), 웹/앱 전용 표현을 로컬 경로로 고친 뒤")
        print("      python tools/skillkit.py sync (Claude Code용 사본)")
        return 0
    if a.cmd == "sync":
        r = sync(os.path.abspath(a.project), a.check)
        verb = "다름" if a.check else "반영"
        print(f"추가 {len(r['added'])} · 갱신 {len(r['updated'])} · 같음 {len(r['same'])} ({verb})")
        for k, lab in (("added", "추가"), ("updated", "갱신")):
            for n in r[k]:
                print(f"   {lab}: {n}")
        for n in r["orphan"]:
            print(f"   참고: .claude/skills/{n} 는 원본(.agents/skills)에 없습니다 — Claude 전용이면 그대로, 아니면 정리")
        return 1 if a.check and (r["added"] or r["updated"]) else 0
    if a.cmd == "import":
        try:
            d = import_skill(os.path.expanduser(a.src), os.path.abspath(a.project), a.force)
        except (FileNotFoundError, FileExistsError) as e:
            print("오류: " + str(e)); return 2
        print("가져왔습니다: " + d + "\n다음: python tools/skillkit.py sync, 전역 쪽은 필요 없으면 지워 컨텍스트를 가볍게")
        return 0
    if a.cmd == "bundle":
        probs = [p for p in lint(a.skill_dir) if p[0] == "FAIL"]
        if probs:
            print("묶기 전에 고칠 것: " + "; ".join(m for _l, m in probs)); return 2
        for zp in bundle(a.skill_dir, a.out):
            print("만들었습니다: " + zp)
        return 0
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
