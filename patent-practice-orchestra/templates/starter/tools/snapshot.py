# -*- coding: utf-8 -*-
"""입력 스냅샷 — 작업에 넘길 입력 파일들의 해시 목록을 고정한다(원본을 복제하지 않음).

  python tools/snapshot.py <작업장> --id DEMO-SNAPSHOT-001 case/claims.csv case/elements.csv record/originals/DEMO-EV-001.txt ...

snapshots/<ID>/manifest.json에 경로·해시를 적는다. 같은 ID가 있으면 덮어쓰지 않는다.
작업 계약의 input_snapshot이 이 ID를 가리키고, contract_check.py가 지금 파일과 대조한다.
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import inside, sha256_file, utf8, write_json


def make(ws, sid, files, now=None):
    ws = Path(ws).resolve()
    out = ws / "snapshots" / sid / "manifest.json"
    if out.exists():
        raise SystemExit("같은 스냅샷 ID가 있음 — 새 ID를 쓰세요: " + sid)
    items = []
    for rel in files:
        p = inside(ws, rel)
        if p is None or not p.is_file():
            raise SystemExit("파일 없음 또는 작업장 밖: " + rel)
        items.append({"path": rel, "sha256": sha256_file(p)})
    write_json(out, {"snapshot_id": sid, "created_at": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "files": items})
    return out


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="입력 스냅샷 만들기")
    ap.add_argument("workspace")
    ap.add_argument("--id", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    out = make(a.workspace, a.id, a.files)
    sys.stdout.write("스냅샷: {} ({}개 파일)\n".format(Path(out).relative_to(Path(a.workspace).resolve()).as_posix(), len(a.files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
