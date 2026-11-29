#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 생성 (표준 라이브러리만 사용)

starter/.agents/skills/agent-harness 를 다음 세 형태로 ../upload/ 에 만든다.
  1) agent-harness.zip      : ZIP 최상위가 스킬 폴더 (claude.ai 업로드용)
  2) agent-harness-flat.zip : ZIP 최상위에 SKILL.md (Gemini·ChatGPT·Gemini Enterprise 등)
  3) agent-harness/         : 압축 안 푼 폴더 (Claude Code·Codex·Antigravity·Cursor 복사용)
scripts/agentkit.py 는 tools/agentkit.py 최신본으로 갱신해 넣고, 캐시 파일은 뺀다.
실행:  python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
NAME = "agent-harness"
SKILL_SRC = os.path.join(STARTER, ".agents", "skills", NAME)
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))
SKIP = ("__pycache__", ".DS_Store", "Thumbs.db")


def build_tree(dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(SKILL_SRC, dst, ignore=shutil.ignore_patterns(*SKIP, "*.pyc"))
    os.makedirs(os.path.join(dst, "scripts"), exist_ok=True)
    shutil.copy2(os.path.join(HERE, "agentkit.py"), os.path.join(dst, "scripts", "agentkit.py"))


def zip_tree(root, zip_path, arc_prefix):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(root):
            dirs.sort()
            for f in sorted(files):
                p = os.path.join(base, f)
                rel = os.path.relpath(p, root).replace(os.sep, "/")
                z.write(p, f"{arc_prefix}/{rel}" if arc_prefix else rel)


def main():
    os.makedirs(UPLOAD, exist_ok=True)
    folder = os.path.join(UPLOAD, NAME)
    build_tree(folder)
    zip_tree(folder, os.path.join(UPLOAD, NAME + ".zip"), NAME)
    zip_tree(folder, os.path.join(UPLOAD, NAME + "-flat.zip"), "")
    n = sum(len(fs) for _b, _d, fs in os.walk(folder))
    print(f"생성 완료: upload/{NAME}/ ({n}개 파일), {NAME}.zip, {NAME}-flat.zip")


if __name__ == "__main__":
    main()
