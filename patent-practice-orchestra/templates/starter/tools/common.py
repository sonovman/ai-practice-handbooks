# -*- coding: utf-8 -*-
"""patent-practice-orchestra 공통 함수 (표준 라이브러리만).

- 파일 읽기·해시, 작업장 경로 검사(심볼릭 링크를 따라간 실제 경로가 작업장 안인지)
- 작은 JSON 스키마 검사기(type·required·properties·enum·pattern·items·minItems·additionalProperties)
- 검사 결과 네 값: PASS(통과) · WARN(주의) · FAIL(실패) · UNVERIFIED(미검증)
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent          # starter(패키지) 폴더
SCHEMAS = PKG / "schemas"

PASS, WARN, FAIL, UNVERIFIED = "통과", "주의", "실패", "미검증"
ORDER = {PASS: 0, UNVERIFIED: 1, WARN: 2, FAIL: 3}

RESULT_STATUSES = ["ready_for_review", "partial", "needs_input", "needs_decision", "failed", "cancelled"]
STATEMENT_TYPES = ["confirmed_fact", "party_assertion", "engineer_estimate", "analysis_opinion", "unverified"]
CHECK_TYPES = ["exists", "extract_match", "original_visual", "context_review", "expert_application"]
CHECK_RESULTS = ["pass", "warn", "fail", "unverified"]
APPROVAL_TYPES = ["BASIS_APPROVAL", "QUESTION_RELEASE", "PUBLIC_SCOPE_RELEASE", "POSITION_APPROVAL",
                  "COUNSEL_BRIEF_RELEASE", "TRIBUNAL_PACKAGE_RELEASE", "REVIEW_REPLY_RELEASE",
                  "ANALYSIS_REPORT_RELEASE"]


KIT_TOOLS = {"construe_check": "claim-construction", "apply_to_ledger": "claim-construction",
             "design_around_eval": "design-around"}


def kit_tool(name):
    """31·32편 도구 불러오기 — 사건 작업장에서는 tools/에 설치돼 있고, 패키지에서는 kits/<키트>/tools/에 있다."""
    import importlib
    here = Path(__file__).resolve().parent
    for d in (here, PKG / "kits" / KIT_TOOLS[name] / "tools"):
        if (d / (name + ".py")).is_file():
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
            return importlib.import_module(name)
    return None


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def write_json(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def inside(root, rel):
    """rel을 root 기준으로 풀고(심볼릭 링크 포함) root 안이면 실제 경로, 아니면 None."""
    root = Path(root).resolve()
    p = (root / rel).resolve()
    try:
        p.relative_to(root)
    except ValueError:
        return None
    return p


def task_file(ws, p):
    """작업지시서 경로: 그대로 있으면 그 파일, 아니면 작업장 기준 상대경로로."""
    q = Path(p)
    if q.is_file():
        return q.resolve()
    return (Path(ws) / p).resolve()


def worst(results):
    w = PASS
    for r in results:
        if ORDER[r[0]] > ORDER[w]:
            w = r[0]
    return w


def report(title, results, out=None):
    """results: [(결과, 항목, 설명)] → 표 문자열."""
    lines = ["# " + title, "", "| 결과 | 항목 | 설명 |", "|---|---|---|"]
    for r, item, msg in results:
        lines.append("| {} | {} | {} |".format(r, item, str(msg).replace("|", "/")))
    counts = {k: sum(1 for r in results if r[0] == k) for k in (FAIL, WARN, UNVERIFIED, PASS)}
    lines += ["", "합계: 실패 {} · 주의 {} · 미검증 {} · 통과 {} → 전체 {}".format(
        counts[FAIL], counts[WARN], counts[UNVERIFIED], counts[PASS], worst(results) if results else UNVERIFIED)]
    text = "\n".join(lines) + "\n"
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
    return text


# ── 작은 스키마 검사기 ─────────────────────────────────────────────
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}


def validate(data, schema, path="$"):
    """스키마 일부 기능만 지원. 오류 문자열 목록을 돌려준다."""
    errs = []
    t = schema.get("type")
    if t:
        ok = isinstance(data, _TYPES[t]) and not (t in ("integer", "number") and isinstance(data, bool))
        if not ok:
            return ["{}: {} 형식이어야 함".format(path, t)]
    if "enum" in schema and data not in schema["enum"]:
        errs.append("{}: 허용값 {} 중 하나여야 함".format(path, schema["enum"]))
    if isinstance(data, str):
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errs.append("{}: 형식({}) 불일치".format(path, schema["pattern"]))
        if schema.get("minLength") and len(data) < schema["minLength"]:
            errs.append("{}: 비어 있음".format(path))
    if isinstance(data, list):
        if len(data) < schema.get("minItems", 0):
            errs.append("{}: 최소 {}개".format(path, schema["minItems"]))
        if "items" in schema:
            for i, x in enumerate(data):
                errs += validate(x, schema["items"], "{}[{}]".format(path, i))
    if isinstance(data, dict):
        for k in schema.get("required", []):
            if k not in data:
                errs.append("{}: 필수 항목 '{}' 없음".format(path, k))
        props = schema.get("properties", {})
        for k, v in data.items():
            if k in props:
                errs += validate(v, props[k], path + "." + k)
            elif schema.get("additionalProperties") is False:
                errs.append("{}: 정의되지 않은 항목 '{}'".format(path, k))
    return errs


def load_schema(name):
    return read_json(SCHEMAS / name)


def approvals(ws):
    """approvals/*.json → {approval_id: 기록}."""
    out = {}
    d = Path(ws) / "approvals"
    if d.is_dir():
        for p in sorted(d.glob("*.json")):
            try:
                a = read_json(p)
                out[a.get("approval_id", p.stem)] = a
            except Exception:
                out[p.stem] = {"_broken": True}
    return out


def resolve_approval(ws, ref):
    """승인 ID 또는 승인 종류 → (승인 ID, 기록). 종류면 대체되지 않은 유효한 최신 승인."""
    allap = approvals(ws)
    if ref not in APPROVAL_TYPES:
        return ref, allap.get(ref)
    superseded = {s for a in allap.values() for s in a.get("supersedes", [])}
    cands = [(k, a) for k, a in sorted(allap.items())
             if a.get("approval_type") == ref and k not in superseded]
    valid = [(k, a) for k, a in cands if approval_state(ws, a)[0] == "valid"]
    if valid:
        return valid[-1]
    return (cands[-1] if cands else (ref, None))


def approval_state(ws, a):
    """승인 기록이 지금 파일에 그대로 적용되는가: valid / stale / missing / not_approved / broken."""
    if a.get("_broken"):
        return "broken", "승인 파일을 읽지 못함"
    if a.get("decision") not in ("approved", "approved_with_conditions"):
        return "not_approved", "결정: {}".format(a.get("decision"))
    for ref in a.get("artifact_refs", []):
        p = inside(ws, ref.get("path", ""))
        if p is None or not p.is_file():
            return "missing", "대상 파일 없음: {}".format(ref.get("path"))
        if sha256_file(p) != ref.get("sha256"):
            return "stale", "승인 뒤 내용이 바뀜: {}".format(ref.get("path"))
    return "valid", "승인 당시 내용과 같음"
