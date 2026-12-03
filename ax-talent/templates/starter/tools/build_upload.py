#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 (표준 라이브러리만)

.agents/skills/의 두 스킬 → ../upload/ 에 스킬마다
  <이름>.zip (폴더가 맨 위, Claude) · <이름>-flat.zip (SKILL.md가 맨 위, ChatGPT·Gemini 등) · <이름>/ 폴더
도구는 scripts/ 에 함께 넣습니다.
실행: python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))
SKILLS = {
    "ax-talent-assessor": ["common.py", "score_audit.py", "panel_score.py", "assessment_lint.py", "calibration.py"],
    "ax-practice-coach": ["common.py", "routine_log.py", "calibration.py"],
}
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def build(name, tools):
    src = os.path.join(STARTER, ".agents", "skills", name)
    folder = os.path.join(UPLOAD, name)
    if os.path.exists(folder):
        shutil.rmtree(folder)
    shutil.copytree(src, folder, ignore=IGNORE)
    os.makedirs(os.path.join(folder, "scripts"), exist_ok=True)
    for f in tools:
        shutil.copy2(os.path.join(HERE, f), os.path.join(folder, "scripts", f))
    for zname, prefix in ((name + ".zip", name + "/"), (name + "-flat.zip", "")):
        with zipfile.ZipFile(os.path.join(UPLOAD, zname), "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(folder):
                dirs.sort()
                for f in sorted(files):
                    p = os.path.join(base, f)
                    z.write(p, prefix + os.path.relpath(p, folder).replace(os.sep, "/"))
    return folder


def main():
    os.makedirs(UPLOAD, exist_ok=True)
    for name, tools in SKILLS.items():
        build(name, tools)
        print("생성 완료: upload/%s/, %s.zip, %s-flat.zip" % (name, name, name))


if __name__ == "__main__":
    main()
