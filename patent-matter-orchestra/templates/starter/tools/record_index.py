# -*- coding: utf-8 -*-
"""기록 목록: record/ 아래 파일을 훑어 record/INDEX.csv를 만든다(원본은 건드리지 않음).
호증 번호는 파일 이름에서 '갑 제3호증', '을2', '갑4-1' 같은 표기를 찾아 추정한다. internal/은 목록에서 뺀다.
사용: python tools/record_index.py"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, write_csv, ROOT

EX = re.compile(r"(갑|을)\s*제?\s*(\d+)\s*(?:호증)?(?:\s*[-의]\s*(\d+))?")


def index(root=ROOT):
    root, rows = Path(root), []
    for p in sorted((root / "record").rglob("*")):
        if not p.is_file() or "text" in p.relative_to(root / "record").parts[:1] or "internal" in p.parts \
                or p.name in ("INDEX.csv", "README.md"):
            continue
        m = EX.search(p.stem)
        ex = (m.group(1) + str(int(m.group(2))) + (f"-{int(m.group(3))}" if m.group(3) else "")) if m else ""
        txt = root / "record/text" / f"{(ex or p.stem)}.txt"
        rows.append({"file": p.relative_to(root).as_posix(), "ext": p.suffix.lower(), "kb": round(p.stat().st_size / 1024, 1),
                     "exhibit": ex, "text": "있음" if txt.exists() or (root / "record/text" / f"{p.stem}.txt").exists() else ""})
    for t in sorted((root / "record/text").glob("*.txt")):
        if not any(r["exhibit"] == t.stem or Path(r["file"]).stem == t.stem for r in rows):
            m = EX.fullmatch(t.stem)
            rows.append({"file": t.relative_to(root).as_posix(), "ext": ".txt", "kb": round(t.stat().st_size / 1024, 1),
                         "exhibit": t.stem if m else "", "text": "있음"})
    write_csv(root / "record/INDEX.csv", rows, ["file", "ext", "kb", "exhibit", "text"])
    return rows


def main():
    utf8()
    rows = index()
    ex = sorted({r["exhibit"] for r in rows if r["exhibit"]})
    print(f"파일 {len(rows)}개 · 호증 {len(ex)}개({', '.join(ex)}) · 텍스트 없는 파일 {sum(not r['text'] for r in rows)}개 → record/INDEX.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
