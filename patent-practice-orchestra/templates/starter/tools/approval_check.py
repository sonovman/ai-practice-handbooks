# -*- coding: utf-8 -*-
"""의미 기반 승인 기록과 영향 추적.

  # 사람이 승인 화면(또는 확인 절차) 대신 직접 실행 — 에이전트·워커는 쓰지 않는다
  python tools/approval_check.py record <작업장> --type COUNSEL_BRIEF_RELEASE --decision approved \
      --actor HUMAN-01 --artifact artifacts/brief-v1.md --snapshot DEMO-SNAPSHOT-001 [--condition ...] [--unresolved ...]

  # 상태 점검: 승인이 지금 파일에 그대로 적용되는지, 바뀐 입력이 무엇을 흔드는지, Orca 관문과 맞는지
  python tools/approval_check.py status <작업장> [--changed CLAIM-001@v1 ...] [--orca-gates gates.json] [--report 결과.md]

영향 추적은 case/links.csv(from_id가 to_id에 기대는 관계)를 거꾸로 따라가
case/artifacts.json의 산출물과 그 산출물을 대상으로 한 승인을 '재확인 필요'로 표시한다.
과거 승인은 지우지 않는다. 해시는 내용 변경 탐지용이며 승인자 신원을 증명하지 않는다.
"""
import argparse
import sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deep_analysis  # noqa: E402
from common import (APPROVAL_TYPES, FAIL, PASS, WARN, approval_state, approvals, inside,
                    load_schema, read_csv, read_json, report, sha256_file, task_file, utf8, validate,
                    worst, write_json)


def record(ws, typ, decision, actor, artifacts, snapshot, conditions=(), unresolved=(), supersedes=(),
           approval_id=None, entry="manual_file_confirmed", scope=None, now=None):
    ws = Path(ws).resolve()
    if typ not in APPROVAL_TYPES:
        raise SystemExit("승인 종류가 아님: " + typ)
    refs = []
    for rel in artifacts:
        p = inside(ws, rel)
        if p is None or not p.is_file():
            raise SystemExit("승인 대상 파일 없음: " + rel)
        refs.append({"path": rel, "sha256": sha256_file(p)})
    existing = approvals(ws)
    if not approval_id:
        n = sum(1 for a in existing.values() if a.get("approval_type") == typ) + 1
        approval_id = "APR-{}-{:03d}".format(typ.replace("_", "-"), n)
    if approval_id in existing:
        raise SystemExit("같은 승인 ID가 있음 — 덮어쓰지 않습니다: " + approval_id)
    rec = {"approval_id": approval_id, "approval_type": typ, "decision": decision, "actor_id": actor,
           "recorded_at": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "artifact_refs": refs, "input_snapshot_ref": snapshot, "conditions": list(conditions),
           "unresolved_items": list(unresolved), "supersedes": list(supersedes), "entry_method": entry}
    if scope:
        rec["scope"] = scope
    errs = validate(rec, load_schema("approval.schema.json"))
    if errs:
        raise SystemExit("승인 기록 형식 오류: " + "; ".join(errs))
    write_json(ws / "approvals" / (approval_id + ".json"), rec)
    return rec


def impacted(ws, changed):
    """바뀐 ID에서 출발해 그것에 기대는 노드를 모두 찾는다."""
    links = read_csv(Path(ws) / "case" / "links.csv")
    rev = {}
    for l in links:
        rev.setdefault(l["to_id"], []).append(l["from_id"])
    seen, q = set(), deque(changed)
    while q:
        x = q.popleft()
        for y in rev.get(x, []):
            if y not in seen:
                seen.add(y)
                q.append(y)
    return seen


def status(ws, changed=(), orca_gates=None):
    ws = Path(ws).resolve()
    res = []
    allap = approvals(ws)
    schema = load_schema("approval.schema.json")
    superseded = {s for a in allap.values() for s in a.get("supersedes", [])}
    for aid, a in sorted(allap.items()):
        errs = [] if a.get("_broken") else validate(a, schema)
        if errs:
            res.append((FAIL, aid, "형식 오류: " + "; ".join(errs)))
            continue
        if aid in superseded:
            res.append((PASS, aid, "대체됨(기록 보존)"))
            continue
        st, why = approval_state(ws, a)
        level = {"valid": PASS, "stale": FAIL, "missing": FAIL, "not_approved": WARN}.get(st, FAIL)
        msg = "{} · {} · {}".format(a["approval_type"], st, why)
        if a.get("unresolved_items"):
            msg += " · 미확인 {}건 승계".format(len(a["unresolved_items"]))
        res.append((level, aid, msg))
    if changed:
        hit = impacted(ws, changed)
        arts = read_json(ws / "case" / "artifacts.json") if (ws / "case" / "artifacts.json").is_file() else []
        hit_paths = {x["path"] for x in arts if x["artifact_id"] in hit}
        res.append((WARN, "영향 범위", "{} → 영향 {}개: {}".format(", ".join(changed), len(hit), ", ".join(sorted(hit)))))
        for x in arts:
            if x["artifact_id"] in hit:
                res.append((WARN, x["artifact_id"], "입력 변경됨(stale) — 다시 검토: " + x["path"]))
        for aid, a in sorted(allap.items()):
            if aid in superseded or a.get("_broken"):
                continue
            if {r["path"] for r in a.get("artifact_refs", [])} & hit_paths:
                res.append((FAIL, aid, "기대는 입력이 바뀜 — 이 승인으로 다음 단계 진행 불가, 재승인 판단 필요"))
    for _lv, k, m in deep_analysis.pending(ws):
        res.append((WARN, "정밀 분석 " + k, m))
    if orca_gates:
        for g in read_json(task_file(ws, orca_gates)):
            a = allap.get(g.get("approval_id"))
            if not a:
                res.append((FAIL, "Orca 관문 " + g.get("gate_id", "?"), "대응하는 사건 승인 기록 없음 — 후속 작업 보류"))
            elif (g.get("resolution") in ("yes", "approved", "진행")) != (a["decision"] in ("approved", "approved_with_conditions")):
                res.append((FAIL, "Orca 관문 " + g.get("gate_id", "?"), "실행 화면과 승인 기록이 다름 — 사건 승인 기록이 기준. 동기화 문제 보고"))
            else:
                res.append((PASS, "Orca 관문 " + g.get("gate_id", "?"), "승인 기록과 같음"))
    return res


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="승인 기록과 영향 추적")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("workspace")
    r.add_argument("--type", required=True)
    r.add_argument("--decision", required=True, choices=["approved", "approved_with_conditions", "rework", "hold", "rejected"])
    r.add_argument("--actor", required=True)
    r.add_argument("--artifact", action="append", required=True)
    r.add_argument("--snapshot", required=True)
    r.add_argument("--condition", action="append", default=[])
    r.add_argument("--unresolved", action="append", default=[])
    r.add_argument("--supersedes", action="append", default=[])
    r.add_argument("--id")
    r.add_argument("--entry", default="manual_file_confirmed", choices=["approval_ui", "manual_file_confirmed"])
    s = sub.add_parser("status")
    s.add_argument("workspace")
    s.add_argument("--changed", action="append", default=[])
    s.add_argument("--orca-gates")
    s.add_argument("--report")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        rec = record(a.workspace, a.type, a.decision, a.actor, a.artifact, a.snapshot, a.condition,
                     a.unresolved, a.supersedes, a.id, a.entry)
        sys.stdout.write("승인 기록: approvals/{}.json ({} · {})\n".format(rec["approval_id"], rec["approval_type"], rec["decision"]))
        return 0
    res = status(a.workspace, a.changed, a.orca_gates)
    sys.stdout.write(report("승인·영향 점검", res, a.report))
    return 1 if worst(res) == FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
