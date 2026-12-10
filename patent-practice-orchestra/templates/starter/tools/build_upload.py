#!/usr/bin/env python3
"""웹 앱 업로드용 스킬 묶음 만들기 (핸드북 53).

  python tools/build_upload.py              # dist/ 에 만들기
  python tools/build_upload.py --out ../upload

스킬 두 개(patent-practice-orchestra · tribunal-rebuttal)를 점검하고 스킬마다 세 가지를 만듭니다.
  <이름>.zip        ZIP 최상위가 <이름>/ 폴더   → Claude(사용자 지정 > 스킬), ChatGPT(스킬)
  <이름>-flat.zip   ZIP 최상위에 SKILL.md       → Microsoft 365 Copilot(스킬 업로드)
  <이름>/           압축하지 않은 폴더          → Gemini(스킬 폴더 업로드)
조정 스킬에는 스키마 4종과 기존 관문 대응표를 references/에 함께 넣습니다.
"""
import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = {
    "patent-practice-orchestra": [
        ("schemas/task.schema.json", "references/schemas/task.schema.json"),
        ("schemas/result.schema.json", "references/schemas/result.schema.json"),
        ("schemas/approval.schema.json", "references/schemas/approval.schema.json"),
        ("schemas/matter.schema.json", "references/schemas/matter.schema.json"),
        ("config/legacy-gates.csv", "references/legacy-gates.csv"),
    ],
    "tribunal-rebuttal": [],
}


def lint_skill(skill_md):
    """SKILL.md 앞머리 점검: name = 폴더 이름(영문 소문자·숫자·하이픈), description 1~200자."""
    text = Path(skill_md).read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return ["앞머리(---) 없음"]
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    errs = []
    name = meta.get("name", "")
    if name != Path(skill_md).parent.name:
        errs.append("name({})이 폴더 이름과 다름".format(name))
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or "-"):
        errs.append("name은 영문 소문자·숫자·하이픈만")
    desc = meta.get("description", "")
    if not desc:
        errs.append("description 없음")
    elif len(desc) > 200:
        errs.append("description {}자 > 200자".format(len(desc)))
    if "<" in desc or ">" in desc:
        errs.append("description에 꺾쇠(<>) 금지")
    return errs


def build_one(root, dist, name, extras):
    src = root / ".agents" / "skills" / name
    errs = lint_skill(src / "SKILL.md")
    if errs:
        raise SystemExit("스킬 점검 실패({}): {}".format(name, "; ".join(errs)))
    folder = dist / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(src, folder)
    for rel, dst in extras:
        p = root / rel
        if p.is_file():
            (folder / dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, folder / dst)
    files = sorted(f for f in folder.rglob("*") if f.is_file())
    with zipfile.ZipFile(dist / (name + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, name + "/" + f.relative_to(folder).as_posix())
    with zipfile.ZipFile(dist / (name + "-flat.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(folder).as_posix())
    return [name + ".zip", name + "-flat.zip", name + "/"]


def build(root, dist):
    dist.mkdir(parents=True, exist_ok=True)
    made = []
    for name, extras in SKILLS.items():
        made += build_one(root, dist, name, extras)
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="웹 앱 업로드용 스킬 묶음 만들기")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args(argv)
    made = build(ROOT, Path(a.out))
    sys.stdout.write("만듦 ({}): {}\n".format(a.out, ", ".join(made)))
    sys.stdout.write("Claude·ChatGPT → <이름>.zip · Copilot → <이름>-flat.zip · Gemini → <이름>/ 폴더\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
