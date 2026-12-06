"""스킬을 점검하고 각 앱에 올릴 묶음을 만든다.

  python tools/build_upload.py                # 기본: ../upload 에 만든다
  python tools/build_upload.py --out D:\\upload

하는 일
  1) tools/md_check.py → 스킬 scripts/md_check.py 로 복사(원본 하나만 고치면 되게)
  2) SKILL.md 점검: name = 폴더 이름(영문 소문자·숫자·하이픈), description 1~200자
  3) .claude/skills/<이름>/ 를 .agents/skills/<이름>/ 와 같게 맞춤(Claude Code용)
  4) <이름>.zip(폴더가 맨 위) · <이름>-flat.zip(SKILL.md가 맨 위) · <이름>/ 폴더
표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "md-convert"
FIXED_TIME = (2026, 12, 6, 0, 0, 0)


def frontmatter(text: str) -> dict:
    m = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def validate(skill_dir: Path) -> list[str]:
    errs = []
    f = skill_dir / "SKILL.md"
    if not f.exists():
        return ["SKILL.md 없음"]
    fm = frontmatter(f.read_text(encoding="utf-8"))
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != skill_dir.name:
        errs.append(f"name '{name}' 이 폴더 이름 '{skill_dir.name}' 과 다름")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or "-"):
        errs.append("name 은 영문 소문자·숫자·하이픈만")
    if not 1 <= len(desc) <= 200:
        errs.append(f"description 길이 {len(desc)}자(1~200자)")
    if "<" in desc or ">" in desc:
        errs.append("description 에 < > 를 쓰지 않는다")
    return errs


def files_of(d: Path) -> list[Path]:
    return sorted(p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def write_zip(zpath: Path, base: Path, prefix: str) -> None:
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files_of(base):
            arc = (prefix + "/" if prefix else "") + p.relative_to(base).as_posix()
            zi = zipfile.ZipInfo(arc, FIXED_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())


def run(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(root.parent / "upload"))
    a = ap.parse_args(argv)
    src = root / ".agents" / "skills" / NAME
    (src / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "tools" / "md_check.py", src / "scripts" / "md_check.py")
    errs = validate(src)
    if errs:
        for e in errs:
            print("[오류]", e)
        return 1
    claude = root / ".claude" / "skills" / NAME
    if claude.exists():
        shutil.rmtree(claude)
    shutil.copytree(src, claude, ignore=shutil.ignore_patterns("__pycache__"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_zip(out / f"{NAME}.zip", src, NAME)
    write_zip(out / f"{NAME}-flat.zip", src, "")
    if (out / NAME).exists():
        shutil.rmtree(out / NAME)
    shutil.copytree(src, out / NAME, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"점검 통과 · {NAME}.zip · {NAME}-flat.zip · {NAME}/ → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
