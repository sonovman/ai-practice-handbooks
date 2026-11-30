#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 (표준 라이브러리만)

.agents/skills/ztd-chart-maker → ../upload/ 에
  ztd-chart-maker.zip (폴더가 맨 위, Claude) · ztd-chart-maker-flat.zip (SKILL.md가 맨 위) · 폴더
도구(table_to_spec · spec_lint · make_dashboard)를 scripts/ 에 함께 넣습니다.
실행: python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
NAME = "ztd-chart-maker"
SRC = os.path.join(STARTER, ".agents", "skills", NAME)
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))


def main():
    os.makedirs(UPLOAD, exist_ok=True)
    folder = os.path.join(UPLOAD, NAME)
    if os.path.exists(folder):
        shutil.rmtree(folder)
    shutil.copytree(SRC, folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    os.makedirs(os.path.join(folder, "scripts"), exist_ok=True)
    for f in ("table_to_spec.py", "spec_lint.py", "make_dashboard.py"):
        shutil.copy2(os.path.join(HERE, f), os.path.join(folder, "scripts", f))
    for zname, prefix in ((NAME + ".zip", NAME + "/"), (NAME + "-flat.zip", "")):
        with zipfile.ZipFile(os.path.join(UPLOAD, zname), "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(folder):
                dirs.sort()
                for f in sorted(files):
                    p = os.path.join(base, f)
                    z.write(p, prefix + os.path.relpath(p, folder).replace(os.sep, "/"))
    print("생성 완료: upload/%s/, %s.zip, %s-flat.zip" % (NAME, NAME, NAME))


if __name__ == "__main__":
    main()
