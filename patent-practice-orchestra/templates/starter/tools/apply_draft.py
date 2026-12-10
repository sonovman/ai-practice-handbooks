# -*- coding: utf-8 -*-
"""사람이 확인한 초안을 공통 사건 데이터(case/)에 반영 — 사람이 지시했을 때만.

  python tools/apply_draft.py . work/T-UND-001/attempt-001/elements-draft.csv case/elements.csv --actor HUMAN-01

- 원본은 work/ 아래 파일, 대상은 case/ 아래 파일만 허용합니다(record/·approvals/는 대상이 될 수 없음).
- 덮어쓰기 전 파일은 audit/backup/ 에 남기고, 변경 전후 해시·지시자를 audit/data-changes.jsonl 에 기록합니다.
- 반영한 뒤에는 그 case/ 파일에 대한 승인(예: BASIS_APPROVAL)을 사람이 새로 기록합니다.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import inside, sha256_file, utf8  # noqa: E402


def apply(ws, src, dst, actor, now=None):
    ws = Path(ws).resolve()
    if not src.startswith("work/"):
        raise SystemExit("원본은 work/ 아래 초안이어야 합니다: " + src)
    if not dst.startswith("case/"):
        raise SystemExit("대상은 case/ 아래 파일이어야 합니다: " + dst)
    s, d = inside(ws, src), inside(ws, dst)
    if s is None or not s.is_file():
        raise SystemExit("초안 파일이 없습니다: " + src)
    if d is None:
        raise SystemExit("대상 경로가 작업장 밖입니다: " + dst)
    at = now or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    before = sha256_file(d) if d.is_file() else None
    if d.is_file():
        b = ws / "audit" / "backup" / "{}-{}".format(at, d.name)
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(d, b)
    shutil.copyfile(s, d)
    rec = {"at": at, "actor": actor, "from": src, "to": dst, "sha256_before": before, "sha256_after": sha256_file(d)}
    with open(ws / "audit" / "data-changes.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="초안을 사건 데이터에 반영")
    ap.add_argument("workspace")
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--actor", required=True)
    a = ap.parse_args(argv)
    rec = apply(a.workspace, a.src, a.dst, a.actor)
    sys.stdout.write("반영: {} → {} (기록 audit/data-changes.jsonl)\n다음: 사람이 이 파일에 대한 승인을 새로 기록하세요.\n".format(rec["from"], rec["to"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
