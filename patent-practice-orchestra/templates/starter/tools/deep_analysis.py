# -*- coding: utf-8 -*-
"""정밀 분석 두 가지 — 먼저 사람에게 묻고, '필요하다'는 답을 기록한 뒤에만 작업지시서를 만든다.

  python tools/deep_analysis.py suggest . [--stage understand|issue] [--issue I-001]
  python tools/deep_analysis.py record  . --kind claim-construction|invention-essence --answer yes|no
                                          --by HUMAN-01 --quote "사용자 답변 그대로" [--stage …] [--issue I-…] [--element E-…]
                                          [--recorded-by human|coordinator] [--note …]
  python tools/deep_analysis.py status  .
  python tools/deep_analysis.py ledger  . --out derived/ledger.json            (사건 데이터 → 31편 입력 원장)
  python tools/deep_analysis.py design-input . --out derived/x.json [--chart …/chart_construed.json] [--issue I-…]

두 가지 정밀 분석
  claim-construction  청구범위 정밀 해석 — 31편 claim-construe 절차·템플릿(용어 선정 → 내부 증거 → 특수 형식 → JSON·점검 → 원장 반영)
  invention-essence   발명의 본질 심층 분석 — 32편 design-around 절차·템플릿을 '과제해결원리·핵심 한정 찾기'로 사용
                      (확인대상발명이나 우리 설계의 차이를 '변경안'으로 적고 문언 → 균등 제한 법리 → 균등 판단 순으로 평가)

- suggest: 사건 데이터에서 신호를 찾아 '물어볼지'와 질문 문장을 보여 줍니다. 판단과 질문은 코디네이터가 합니다.
- record: 사용자의 답을 decisions/DEC-<번호>.json으로 남깁니다. 그 당시 청구항·구성요소·쟁점 파일의 해시를 함께 적어,
  나중에 입력이 바뀌면 '다시 물을지 판단 필요'로 표시합니다. 'no'도 기록합니다(묻고 안 하기로 한 사실이 남도록).
- 승인(approvals/)과 다릅니다: 외부로 내보내는 결정이 아니라 '더 깊게 볼지'를 정하는 업무 범위 결정입니다.
  그래서 코디네이터가 대화에서 받은 답을 그대로 인용해 기록할 수 있습니다(--recorded-by coordinator, --quote 필수).
"""
import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FAIL, PASS, WARN, read_csv, read_json, report, sha256_file, utf8, worst, write_json  # noqa: E402

KINDS = {
    "claim-construction": dict(label="청구범위 정밀 해석", kit="31편 claim-construe", preset="construe",
                               prompt="prompts/16-청구범위-정밀해석.md"),
    "invention-essence": dict(label="발명의 본질 심층 분석", kit="32편 design-around", preset="essence",
                              prompt="prompts/17-발명의-본질-심층분석.md"),
}
BASIS_FILES = ["case/claims.csv", "case/elements.csv", "case/issues.csv"]
STAGE = {"understand": "S1 기술 이해", "issue": "쟁점 분석"}
ADOPT = {"claim-construction": ("construction.json", "construction.json"), "invention-essence": ("essence.md", "essence.md")}
FUNC = re.compile(r"(수단|하는\s*\S*부$|하는\s*\S*부\b|위한\s*\S*부|제어부|구동부|감지부|means)")
DEGREE = re.compile(r"(약\s|실질적|충분|대략|적어도|이상|이하|내지|정도|가까이|substantially|about)")


def _decisions(ws):
    d = Path(ws) / "decisions"
    out = []
    if d.is_dir():
        for p in sorted(d.glob("DEC-*.json")):
            try:
                out.append(read_json(p))
            except Exception:
                out.append({"decision_id": p.stem, "_broken": True})
    return out


def _basis(ws):
    out = {}
    for rel in BASIS_FILES:
        p = Path(ws) / rel
        out[rel] = sha256_file(p) if p.is_file() else None
    return out


def latest(ws, kind, issue=None):
    """그 종류·범위에 대한 가장 최근 결정. issue를 주면 그 쟁점을 다루거나 범위가 '사건 전체'인 결정만."""
    cands = [d for d in _decisions(ws) if not d.get("_broken") and d.get("kind") == kind
             and (not issue or not d.get("issue_ids") or issue in d.get("issue_ids", []))]
    return cands[-1] if cands else None


def basis_changed(ws, dec):
    now = _basis(ws)
    return [k for k, v in dec.get("basis_sha256", {}).items() if now.get(k) != v]


def signals(ws, stage="understand", issue=None):
    ws = Path(ws)
    elements = read_csv(ws / "case" / "elements.csv")
    issues = [r for r in read_csv(ws / "case" / "issues.csv") if not issue or r["issue_id"] == issue]
    prior = read_csv(ws / "case" / "prior_statements.csv")
    claims = read_csv(ws / "case" / "claims.csv")
    matter = read_json(ws / "case" / "matter.json")
    focus = set()
    for r in issues:
        focus |= {x.strip() for x in (r.get("element_ids") or "").replace(";", ",").split(",") if x.strip()}
    els = [e for e in elements if not issue or e["element_id"] in focus]
    cc, ie = [], []
    for e in els:
        t = e.get("text_span", "")
        if FUNC.search(t):
            cc.append("{} '{}' — 기능으로 표현된 구성(기능식 표현): 명세서에 적힌 구조로 좁아지는지 확인".format(e["element_id"], t))
        if DEGREE.search(t):
            cc.append("{} '{}' — 정도·수치 표현: 기준과 측정 조건을 확정해야 함".format(e["element_id"], t))
    for r in issues:
        if r.get("type") == "interpretation":
            cc.append("{} 해석 쟁점: {}".format(r["issue_id"], r.get("question", "")))
        if r.get("type") == "equivalence":
            ie.append("{} 균등 쟁점: {}".format(r["issue_id"], r.get("question", "")))
    iss_ids = {r["issue_id"] for r in issues}
    for p in prior:
        if p.get("affected_issue_id") in iss_ids:
            cc.append("{} 종전 진술이 쟁점 {}에 걸림 — 같은 말을 같은 뜻으로 써야 함".format(p["statement_id"], p["affected_issue_id"]))
            ie.append("{} 종전 진술 — 스스로 좁힌 범위(의식적 제외)인지 확인".format(p["statement_id"]))
    if len({c.get("version") for c in claims}) > 1:
        cc.append("청구항 버전이 둘 이상 — 정정·보정 전후 해석 차이 확인")
    if matter.get("procedure") in ("scope_confirmation_trial", "infringement", "infringement_litigation"):
        ie.append("절차가 {} — 확인대상발명과 특허발명의 차이가 '본질적인가'가 결론을 가를 수 있음".format(matter.get("procedure")))
    if stage == "issue" and issue and not ie:
        ie.append("(신호 약함) 이 쟁점에 균등·종전 진술 신호가 없음")
    return {"claim-construction": cc, "invention-essence": ie}


QUESTION = {
    "claim-construction": ("청구범위 정밀 해석이 필요합니까? 필요하다고 하시면 31편 청구범위 해석 절차(다툼 있는 용어 고르기 → "
                           "명세서·도면·출원경과 순서로 근거 찾기 → 기능식·수치 같은 특수 형식 점검 → 해석표 JSON과 자동 점검 → "
                           "구성요소 표에 반영)를 별도 작업으로 진행하겠습니다. 시간이 더 들지만, 해석이 결론을 가를 때 근거가 남습니다."),
    "invention-essence": ("발명의 본질(이 발명이 문제를 푸는 핵심 원리와, 빠지면 발명이 아닌 핵심 구성)을 심층 분석할 필요가 있습니까? "
                          "필요하다고 하시면 32편 회피설계 판단 절차(모든 독립항 나열 → 핵심·주변 한정 구분 → 확인대상발명의 차이를 "
                          "변경안으로 기술 → 문언·균등 제한 법리·균등 판단 순 평가 → 보고)를 별도 작업으로 진행하겠습니다."),
}


def suggest(ws, stage="understand", issue=None):
    sig = signals(ws, stage, issue)
    res = []
    for kind, info in KINDS.items():
        s = sig[kind]
        prev = latest(ws, kind, issue)
        strong = [x for x in s if not x.startswith("(신호 약함)")]
        if prev and prev.get("stage") != stage:
            res.append((PASS, info["label"], "앞 단계({})에서 {} 답: {} — 이 단계에서 다시 물을 수 있음{}".format(
                STAGE.get(prev.get("stage"), prev.get("stage")), prev["decision_id"], prev["answer"],
                "(이미 한 결과로 충분하면 묻지 않음)" if prev["answer"] == "yes" else "")))
            prev = None
        if prev and not basis_changed(ws, prev):
            res.append((PASS, info["label"], "이미 물음 — {} 답: {} (입력 그대로) · 다시 묻지 않음".format(prev["decision_id"], prev["answer"])))
            continue
        if prev:
            res.append((WARN, info["label"], "{} 이후 입력이 바뀜({}) — 다시 물을지 판단".format(
                prev["decision_id"], ", ".join(basis_changed(ws, prev)))))
        if strong:
            res.append((WARN, info["label"], "물어보기 권장 — 신호 {}개".format(len(strong))))
            for x in strong:
                res.append((WARN, "  신호", x))
            res.append((WARN, "  질문", QUESTION[kind]))
        else:
            res.append((PASS, info["label"], "뚜렷한 신호 없음 — 묻지 않아도 됨(사람이 원하면 언제든 기록 가능)"))
    return res


def record(ws, kind, answer, by, quote, stage="understand", issues=(), elements=(), recorded_by="human", note="", now=None):
    ws = Path(ws).resolve()
    if kind not in KINDS:
        raise SystemExit("종류는 claim-construction 또는 invention-essence")
    if answer not in ("yes", "no"):
        raise SystemExit("--answer 는 yes 또는 no")
    if not (quote or "").strip():
        raise SystemExit("--quote 에 사용자의 답을 그대로 적으세요(코디네이터가 추측한 답은 기록하지 않음)")
    d = ws / "decisions"
    d.mkdir(exist_ok=True)
    n = 1 + len(list(d.glob("DEC-*.json")))
    did = "DEC-{:03d}".format(n)
    rec = {"decision_id": did, "kind": kind, "answer": answer, "stage": stage, "issue_ids": list(issues),
           "element_ids": list(elements), "answered_by": by, "answer_quote": quote, "recorded_by": recorded_by,
           "recorded_at": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "basis_sha256": _basis(ws), "kit": KINDS[kind]["kit"], "note": note}
    write_json(d / (did + ".json"), rec)
    return rec


def status(ws):
    ws = Path(ws).resolve()
    tasks = []
    for p in sorted((ws / "tasks").glob("*.json")):
        try:
            tasks.append(read_json(p))
        except Exception:
            pass
    res = []
    for dec in _decisions(ws):
        if dec.get("_broken"):
            res.append((FAIL, dec["decision_id"], "읽지 못함"))
            continue
        lab = KINDS.get(dec.get("kind"), {}).get("label", dec.get("kind"))
        scope = ", ".join(dec.get("issue_ids") or []) or "사건 전체"
        if dec["answer"] == "no":
            res.append((PASS, dec["decision_id"], "{} · 필요 없음({}) · 범위 {}".format(lab, dec["answered_by"], scope)))
            continue
        used = [t for t in tasks if t.get("deep_analysis", {}).get("decision_id") == dec["decision_id"]]
        changed = basis_changed(ws, dec)
        if not used:
            res.append((WARN, dec["decision_id"], "{} · 필요(yes) · 범위 {} · 작업지시서 아직 없음 → new_task.py . {}".format(
                lab, scope, KINDS[dec["kind"]]["preset"])))
        else:
            for t in used:
                rp = ws / "work" / t["task_id"] / t["attempt_id"] / "result.json"
                st = read_json(rp).get("status") if rp.is_file() else "결과 없음"
                if st != "ready_for_review":
                    res.append((WARN, dec["decision_id"], "{} · {} {} · 결과 {}".format(lab, t["task_id"], t["attempt_id"], st)))
                    continue
                src, dst = ADOPT[dec["kind"]]
                w, c = ws / "work" / t["task_id"] / t["attempt_id"] / src, ws / "case" / dst
                if c.is_file() and w.is_file() and sha256_file(c) == sha256_file(w):
                    res.append((PASS, dec["decision_id"], "{} · {} 결과를 case/{}에 반영함".format(lab, t["task_id"], dst)))
                else:
                    res.append((WARN, dec["decision_id"], "{} · {} 결과 검수 대기 — 사람이 확인 뒤 apply_draft로 case/{}에 반영".format(
                        lab, t["task_id"], dst)))
        if changed:
            res.append((WARN, dec["decision_id"], "결정 뒤 입력이 바뀜: {} — 정밀 분석 결과를 다시 볼지 판단".format(", ".join(changed))))
    if not res:
        res.append((PASS, "정밀 분석", "기록된 결정 없음"))
    return res


def pending(ws):
    """BASIS_APPROVAL·POSITION_APPROVAL 전에 보여 줄 '아직 끝나지 않은 정밀 분석' 목록."""
    return [r for r in status(ws) if r[0] == WARN]


# ── 31·32편 입력 만들기 ──────────────────────────────────────────
def _type(text):
    if FUNC.search(text):
        return "mpf" if "수단" in text or "means" in text else "structure"
    if DEGREE.search(text):
        return "numeric"
    if re.search(r"(없이|않는|않게)", text):
        return "negative"
    return "structure"


def ledger(ws):
    """case/claims.csv·elements.csv(+facts·prior_statements) → 31편 apply_to_ledger.py가 읽는 30편 원장 형식."""
    ws = Path(ws)
    m = read_json(ws / "case" / "matter.json")
    claims = read_csv(ws / "case" / "claims.csv")
    els = read_csv(ws / "case" / "elements.csv")
    prior = read_csv(ws / "case" / "prior_statements.csv")
    issues = read_csv(ws / "case" / "issues.csv")
    facts = read_csv(ws / "case" / "facts.csv")
    by_el = {}
    for r in issues:
        for e in (r.get("element_ids") or "").split(","):
            by_el.setdefault(e.strip(), []).append(r["issue_id"])
    pros = {}
    for p in prior:
        for e, iss in by_el.items():
            if p.get("affected_issue_id") in iss:
                pros.setdefault(e, []).append("{} {}".format(p["statement_id"], p.get("premise", "")))
    lims, rows = [], []
    for e in els:
        eid = e["element_id"]
        lims.append({"id": eid, "text": e["text_span"], "type": _type(e["text_span"]), "proposition": e["text_span"],
                     "intrinsic": "{} · {}".format(e.get("description_ref", ""), e.get("figure_ref", "")).strip(" ·"),
                     "prosecution": "; ".join(pros.get(eid, [])) or "확인 전(출원경과 미검토)"})
        fs = [{"text": "{} {}{} ({})".format(f["property"], f["value"], f["unit"], f["conditions"]), "pin": f["source"]}
              for f in facts if f.get("subject_id") == m.get("product_id")]
        rows.append({"id": eid, "facts": fs, "explanation": ""})
    return {"meta": {"patent": m.get("patent_id", "?"), "claim": 1, "chart_type": "infringement", "stage": "draft",
                     "jurisdiction": m.get("jurisdiction", ""), "target": {"name": m.get("product_id", "?")},
                     "source": "patent-practice-orchestra case/ → 원장 변환", "claims": [c["claim_id"] for c in claims]},
            "limitations": lims, "rows": rows}


def design_input(ws, chart=None, issue=None):
    """32편 design_around_eval.py 입력의 틀. changes(차이)는 워커가 근거와 함께 채웁니다."""
    led = ledger(ws)
    m = read_json(Path(ws) / "case" / "matter.json")
    cons = {}
    if chart:
        for l in chart.get("limitations", []):
            if l.get("construction"):
                cons[l["id"]] = l["construction"]
    lims = [{"id": l["id"], "text": l["text"], "type": l["type"], "construction": cons.get(l["id"], ""),
             "amended_narrowing": False, "argument_estoppel": False, "prosecution": l["prosecution"]}
            for l in led["limitations"]]
    focus = []
    if issue:
        for r in read_csv(Path(ws) / "case" / "issues.csv"):
            if r["issue_id"] == issue:
                focus = [x.strip() for x in r.get("element_ids", "").split(",") if x.strip()]
    return {"meta": {"patent": m.get("patent_id", "?"), "product": m.get("product_id", "?"),
                     "stage": "발명의 본질 분석(사건 대응)", "pending_family": False,
                     "purpose": "invention-essence", "focus_elements": focus,
                     "how_to_fill": "options[0].changes 에 확인대상발명(또는 우리 설계)이 각 한정과 다른 점을 한 줄씩. "
                                    "way_differs·solution_principle_differs 는 근거(way_evidence)가 있을 때만 true."},
            "claims": [{"claim": 1, "independent": True, "limitations": lims}],
            "options": [{"id": "O-TARGET", "name": "{}의 차이 구성".format(m.get("product_id", "대상 제품")),
                         "business": "", "changes": []}]}


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="정밀 분석(청구범위 해석·발명의 본질) 묻기·기록·상태")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suggest")
    s.add_argument("workspace")
    s.add_argument("--stage", default="understand", choices=["understand", "issue"])
    s.add_argument("--issue")
    r = sub.add_parser("record")
    r.add_argument("workspace")
    r.add_argument("--kind", required=True, choices=list(KINDS))
    r.add_argument("--answer", required=True, choices=["yes", "no"])
    r.add_argument("--by", required=True, help="답한 사람 ID(예: HUMAN-01)")
    r.add_argument("--quote", required=True, help="사용자의 답을 그대로")
    r.add_argument("--stage", default="understand", choices=["understand", "issue"])
    r.add_argument("--issue", action="append", default=[])
    r.add_argument("--element", action="append", default=[])
    r.add_argument("--recorded-by", default="human", choices=["human", "coordinator"])
    r.add_argument("--note", default="")
    st = sub.add_parser("status")
    st.add_argument("workspace")
    lg = sub.add_parser("ledger")
    lg.add_argument("workspace")
    lg.add_argument("--out", required=True)
    di = sub.add_parser("design-input")
    di.add_argument("workspace")
    di.add_argument("--out", required=True)
    di.add_argument("--chart")
    di.add_argument("--issue")
    a = ap.parse_args(argv)
    ws = Path(a.workspace).resolve()
    if a.cmd == "suggest":
        res = suggest(ws, a.stage, a.issue)
        sys.stdout.write(report("정밀 분석 — 물어볼지 판단", res))
        sys.stdout.write("답을 받으면: python tools/deep_analysis.py record . --kind <종류> --answer yes|no --by <사람> --quote \"<답 그대로>\"\n")
        return 0
    if a.cmd == "record":
        rec = record(ws, a.kind, a.answer, a.by, a.quote, a.stage, a.issue, a.element, a.recorded_by, a.note)
        sys.stdout.write("기록: decisions/{}.json ({} · {} · 범위 {})\n".format(
            rec["decision_id"], KINDS[a.kind]["label"], a.answer, ", ".join(a.issue) or "사건 전체"))
        if a.answer == "yes":
            nxt = "python tools/new_task.py . {}".format(KINDS[a.kind]["preset"]) + "".join(" --issue " + i for i in a.issue)
            sys.stdout.write("다음: {}  (진행 순서는 {})\n".format(nxt, KINDS[a.kind]["prompt"]))
        return 0
    if a.cmd == "status":
        res = status(ws)
        sys.stdout.write(report("정밀 분석 결정과 진행", res))
        return 1 if worst(res) == FAIL else 0
    out = ws / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.cmd == "ledger":
        write_json(out, ledger(ws))
    else:
        chart = read_json(ws / a.chart) if a.chart else None
        write_json(out, design_input(ws, chart, a.issue))
    sys.stdout.write("작성: {}\n".format(a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
