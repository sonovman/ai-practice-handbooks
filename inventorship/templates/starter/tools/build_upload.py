#!/usr/bin/env python3
"""웹 앱 업로드용 스킬 묶음 만들기 (핸드북 52).

  python tools/build_upload.py              # dist/ 에 만들기
  python tools/build_upload.py --out ../upload

inventorship-interview 스킬을 점검하고 세 가지를 만듭니다.
  inventorship-interview.zip        ZIP 최상위가 inventorship-interview/ 폴더   → Claude(사용자 지정 > 스킬), ChatGPT(스킬)
  inventorship-interview-flat.zip   ZIP 최상위에 SKILL.md             → Microsoft 365 Copilot(스킬 업로드)
  inventorship-interview/           압축하지 않은 폴더                 → Gemini(스킬 폴더 업로드)
신고서 양식·장부 양식(notes/)은 references/ 에 함께 넣습니다.
"""
import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "inventorship-interview"
EXTRAS = [("notes/disclosure-template.md", "references/disclosure-template.md"), ("notes/ledger-template.csv", "references/ledger-template.csv")]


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


def build(root, dist):
    src = root / ".agents" / "skills" / NAME
    errs = lint_skill(src / "SKILL.md")
    if errs:
        raise SystemExit("스킬 점검 실패: " + "; ".join(errs))
    dist.mkdir(parents=True, exist_ok=True)
    folder = dist / NAME
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(src, folder)
    for rel, dst in EXTRAS:
        p = root / rel
        if p.is_file():
            (folder / dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, folder / dst)
    files = sorted(f for f in folder.rglob("*") if f.is_file())
    with zipfile.ZipFile(dist / (NAME + ".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, NAME + "/" + f.relative_to(folder).as_posix())
    with zipfile.ZipFile(dist / (NAME + "-flat.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(folder).as_posix())
    return [NAME + ".zip", NAME + "-flat.zip", NAME + "/"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="웹 앱 업로드용 스킬 묶음 만들기")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args(argv)
    made = build(ROOT, Path(a.out))
    sys.stdout.write("만듦 ({}): {}\n".format(a.out, ", ".join(made)))
    sys.stdout.write("Claude·ChatGPT → inventorship-interview.zip · Copilot → inventorship-interview-flat.zip · Gemini → inventorship-interview/ 폴더\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
