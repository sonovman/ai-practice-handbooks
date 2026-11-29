#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 생성 (표준 라이브러리만 사용)

starter/.claude/skills/md-office 를 ../upload/ 에 세 형태로 만든다.
  1) md-office.zip      : ZIP 최상위가 스킬 폴더 (claude.ai 업로드용)
  2) md-office-flat.zip : ZIP 최상위에 SKILL.md (Gemini·ChatGPT 등)
  3) md-office/         : 압축 안 푼 폴더 (Codex·Antigravity·Cursor 복사용)
scripts/md2docx.py 는 tools/md2docx.py 최신본으로 갱신해 넣는다.
실행:  python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
NAME = "md-office"
SRC = os.path.join(STARTER, ".claude", "skills", NAME)
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))


def main():
    os.makedirs(UPLOAD, exist_ok=True)
    folder = os.path.join(UPLOAD, NAME)
    if os.path.exists(folder):
        shutil.rmtree(folder)
    shutil.copytree(SRC, folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    shutil.copy2(os.path.join(HERE, "md2docx.py"), os.path.join(folder, "scripts", "md2docx.py"))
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
