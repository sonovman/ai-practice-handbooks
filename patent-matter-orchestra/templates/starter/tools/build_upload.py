# -*- coding: utf-8 -*-
"""스킬 사본 맞추기와 웹앱 업로드 묶음.
  python tools/build_upload.py sync          .agents/skills(원본) → .claude/skills(Claude Code용) 복사
  python tools/build_upload.py <출력 폴더>   이름.zip(폴더 포함) · 이름-flat.zip(SKILL.md가 맨 위) · 이름/ 폴더"""
import shutil, sys, zipfile
from pathlib import Path

N = "patent-matter-orchestra"
ROOT = Path(__file__).resolve().parents[1]


def sync(root=ROOT):
    src, dst = Path(root) / ".agents/skills" / N, Path(root) / ".claude/skills" / N
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return dst


def build(root, out):
    src, out = Path(root) / ".agents/skills" / N, Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if (out / N).exists():
        shutil.rmtree(out / N)
    shutil.copytree(src, out / N)
    for name, pre in ((f"{N}.zip", N + "/"), (f"{N}-flat.zip", "")):
        with zipfile.ZipFile(out / name, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(x for x in src.rglob("*") if x.is_file()):
                z.write(p, pre + p.relative_to(src).as_posix())
    return out


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "upload"
    print(sync() if arg == "sync" else build(ROOT, arg))
