#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 (표준 라이브러리만)

.agents/skills/vibe-game-builder → ../upload/ 에 vibe-game-builder.zip(폴더가 맨 위) · -flat.zip(SKILL.md가 맨 위) · 폴더
실행: python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
NAME = "vibe-game-builder"
SRC = os.path.join(STARTER, ".agents", "skills", NAME)
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))


def main():
    os.makedirs(UPLOAD, exist_ok=True)
    folder = os.path.join(UPLOAD, NAME)
    if os.path.exists(folder):
        shutil.rmtree(folder)
    shutil.copytree(SRC, folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    shutil.copy2(os.path.join(HERE, "sprite_sheet.py"), os.path.join(folder, "scripts", "sprite_sheet.py"))
    for zname, prefix in ((NAME + ".zip", NAME + "/"), (NAME + "-flat.zip", "")):
        with zipfile.ZipFile(os.path.join(UPLOAD, zname), "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(folder):
                dirs.sort()
                for f in sorted(files):
                    p = os.path.join(base, f)
                    z.write(p, prefix + os.path.relpath(p, folder).replace(os.sep, "/"))
    print(f"생성 완료: upload/{NAME}/, {NAME}.zip, {NAME}-flat.zip")


if __name__ == "__main__":
    main()
