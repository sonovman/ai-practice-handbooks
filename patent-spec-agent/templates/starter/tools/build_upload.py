#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_upload.py — 웹앱 업로드용 스킬 묶음 생성 (표준 라이브러리만 사용)

starter/.agents/skills/patent-spec-drafter 를 다음 세 형태로 ../upload/ 에 만든다.
  1) patent-spec-drafter.zip      : ZIP 최상위가 스킬 폴더 (claude.ai 스킬 업로드용)
  2) patent-spec-drafter-flat.zip : ZIP 최상위에 SKILL.md (일부 도구용)
  3) patent-spec-drafter/         : 압축 안 푼 폴더 (Claude Code / Antigravity 복사용)

스킬 폴더에는 tools/ 사본도 함께 넣어, 스킬만 받아도 검칙기를 쓸 수 있게 한다.
실행:  python tools/build_upload.py
"""
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.dirname(HERE)
SKILL_SRC = os.path.join(STARTER, ".agents", "skills", "patent-spec-drafter")
UPLOAD = os.path.normpath(os.path.join(STARTER, "..", "upload"))
NAME = "patent-spec-drafter"
TOOL_FILES = ["spec_lint.py", "claims_to_ledger.py", "test_spec_lint.py"]


def build_tree(dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(SKILL_SRC, dst)
    tools_dst = os.path.join(dst, "tools")
    os.makedirs(tools_dst, exist_ok=True)
    for f in TOOL_FILES:
        shutil.copy2(os.path.join(HERE, f), tools_dst)


def zip_tree(root, zip_path, arc_prefix):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _dirs, files in os.walk(root):
            for f in sorted(files):
                p = os.path.join(base, f)
                rel = os.path.relpath(p, root)
                arc = os.path.join(arc_prefix, rel) if arc_prefix else rel
                z.write(p, arc)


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
