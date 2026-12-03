# -*- coding: utf-8 -*-
"""시작 전 점검: 동기화 폴더 밖인지, 필수 파일, 원격 저장소 없음, 기록·텍스트, 두 에이전트용 스킬 사본이 같은지, 기한.
실패가 하나라도 있으면 종료코드 1.
사용: python tools/matter_preflight.py [--today 2026-12-03]"""
import argparse, datetime as dt, filecmp, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_json, report, ROOT

SKILL = "patent-matter-orchestra"
SYNC = ("onedrive", "synologydrive", "google drive", "googledrive", "dropbox", "icloud", "sharepoint")
NEED = ["AGENTS.md", "CLAUDE.md", "case/matter.json", "case/issues.csv", "case/terms.csv", "case/citations.csv",
        f".agents/skills/{SKILL}/SKILL.md", f".claude/skills/{SKILL}/SKILL.md", ".agents/rules/matter-confidential.md"]
DOCS = (".pdf", ".docx", ".hwp", ".hwpx", ".zip", ".txt")


def same_tree(a, b):
    if not (a.exists() and b.exists()):
        return False
    c = filecmp.dircmp(a, b)
    if c.left_only or c.right_only or c.diff_files or c.funny_files:
        return False
    return all(same_tree(a / d, b / d) for d in c.common_dirs)


def check(root, today):
    root, out = Path(root).resolve(), []
    hit = [s for s in SYNC if s in str(root).lower()]
    out.append(("실패" if hit else "통과", "위치", f"동기화 폴더 안({hit}) — 동기화되지 않는 로컬 폴더로 옮기기" if hit else str(root)))
    miss = [n for n in NEED if not (root / n).exists()]
    out.append(("실패" if miss else "통과", "필수 파일", "없음: " + ", ".join(miss) if miss else f"{len(NEED)}개"))
    a, b = root / ".agents/skills" / SKILL, root / ".claude/skills" / SKILL
    if a.exists() and b.exists():
        out.append(("통과" if same_tree(a, b) else "실패", "스킬 사본",
                    "Codex용·Claude용 같음" if same_tree(a, b) else ".agents와 .claude의 스킬이 다름 — .agents를 원본으로 다시 복사"))
    if (root / ".git").exists():
        r = subprocess.run(["git", "-C", str(root), "remote", "-v"], capture_output=True, text=True)
        out.append(("실패" if r.stdout.strip() else "통과", "원격 저장소", "연결됨 — 사건 폴더는 원격 없이" if r.stdout.strip() else "없음(로컬 전용)"))
    else:
        out.append(("통과", "원격 저장소", "git 없음(폴더 프로젝트)"))
    rec = [p for p in (root / "record").rglob("*") if p.is_file() and p.suffix.lower() in DOCS and "internal" not in p.parts]
    out.append(("통과" if rec else "주의", "기록", f"{len(rec)}개" if rec else "record/가 비어 있음"))
    txt = list((root / "record/text").glob("*.txt"))
    out.append(("통과" if txt else "주의", "대조용 텍스트", f"{len(txt)}개" if txt else "extract_text.py를 먼저 실행"))
    if (root / "case/matter.json").exists():
        m = read_json(root / "case/matter.json")
        out.append(("통과" if m.get("stage") in ("심사", "심판", "소송") else "주의", "절차", m.get("stage", "빈칸")))
        for d in m.get("deadlines", []):
            left = (dt.date.fromisoformat(d["date"]) - today).days
            done = d.get("done") is True
            lv = "통과" if done else ("실패" if left < 0 else "주의" if left <= 7 else "통과")
            tag = "완료" if done else (f"D-{left}" if left >= 0 else f"{-left}일 지남 — 이행 확인 뒤 done을 true로")
            out.append((lv, "기한: " + d["what"], f"{d['date']} ({tag})"))
    return out


def main():
    utf8()
    a = argparse.ArgumentParser()
    a.add_argument("--today")
    a.add_argument("--root", default=str(ROOT))
    n = a.parse_args()
    rows = check(n.root, dt.date.fromisoformat(n.today) if n.today else dt.date.today())
    return report([(lv, what, msg) for lv, what, msg in rows], "시작 전 점검")


if __name__ == "__main__":
    sys.exit(main())
