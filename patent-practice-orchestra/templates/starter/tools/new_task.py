# -*- coding: utf-8 -*-
"""단계별 작업지시서(tasks/*.json) 만들기 — JSON을 손으로 쓰지 않도록.

  python tools/new_task.py . <단계> [--issue I-002] [--depends T-REBUT-001] [--outbox 요청.md] [--profile …] [--retry T-…]

단계(프리셋)                         모듈                 역할                선행 승인
  understand        기술 이해          patent-matter-orch.  argument_author     —
  understand-check  분해 대조          patent-matter-orch.  evidence_checker    —            (--depends)
  questions         엔지니어 질문지    patent-matter-orch.  argument_author     BASIS_APPROVAL
  answers           답변 정리          patent-matter-orch.  argument_author     QUESTION_RELEASE
  rebuttal          쟁점 반박안        tribunal-rebuttal    argument_author     BASIS_APPROVAL (--issue)
  attack            반대편 공격        tribunal-rebuttal    opposing_reviewer   BASIS_APPROVAL (--depends)
  brief             대리인 요지서      patent-matter-orch.  argument_author     POSITION_APPROVAL
  brief-attack      요지서 공격        patent-matter-orch.  opposing_reviewer   POSITION_APPROVAL (--depends)
  counsel-review    대리인 서면 검수   patent-matter-orch.  argument_author     COUNSEL_BRIEF_RELEASE
  counsel-check     검수 근거 대조     patent-matter-orch.  evidence_checker    COUNSEL_BRIEF_RELEASE (--depends)
  hearing           기일 문답·증거인부 tribunal-rebuttal    argument_author     BASIS_APPROVAL+POSITION_APPROVAL
  research          공개 선행조사      patent-orchestra     public_researcher   BASIS_APPROVAL+PUBLIC_SCOPE_RELEASE (--outbox)
  construe          청구범위 정밀 해석 patent-matter-orch.  argument_author     사용자 '필요' 결정(DEC-) · 31편 절차   ([--issue])
  essence           발명의 본질 분석   patent-matter-orch.  argument_author     사용자 '필요' 결정(DEC-) · 32편 절차   ([--issue] [--depends 해석 작업])

- construe·essence는 먼저 deep_analysis.py로 사용자에게 묻고 'yes'를 기록해야 만들어집니다('no'면 만들지 않음).
  사건 데이터를 31편 원장 형식(derived/<작업>-ledger.json)이나 32편 입력 틀(derived/<작업>-design-skeleton.json)로 바꿔 스냅샷에 넣습니다.

- 읽기 범위의 파일을 모아 입력 스냅샷(snapshots/SNAP-<작업 ID>-<시도>)을 자동으로 만듭니다.
- 승인은 종류 이름으로 적어 두고, 시작할 때 contract_check.py가 유효한 최신 승인을 찾습니다.
- 역할별 프로필은 config/roles.json의 첫 번째 값. 공격·대조 역할은 의존 작업과 다른 모델 계열을 고릅니다.
- --retry <작업 ID>: 같은 작업을 새 attempt로(이전 결과는 미채택으로 보존).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read_csv as read_csv_rows, read_json, utf8, write_json  # noqa: E402
import snapshot  # noqa: E402
import deep_analysis  # noqa: E402

ORIG = ["record/originals"]
PRESETS = {
    "understand": dict(code="UND", module="patent-matter-orchestra", profile="none", role="argument_author", appr=[],
                       read=["case/claims.csv", "case/elements.csv"] + ORIG,
                       out=["understanding.md", "elements-draft.csv", "result.json"], ret="matter.basis_review",
                       purpose="특허문서 이해 — 청구항 구성요소 분해 초안, 명세서 문단·도면 대응, 다르게 읽힐 말 표시"),
    "understand-check": dict(code="UNDCHK", module="patent-matter-orchestra", profile="none", role="evidence_checker", appr=[],
                             read=ORIG, dep=True, out=["crosscheck.md", "result.json"], ret="matter.basis_review",
                             purpose="분해 초안이 청구항과 글자 단위로 같은지, 빠진 한정·부호 오류가 없는지 대조"),
    "questions": dict(code="QST", module="patent-matter-orchestra", profile="none", role="argument_author", appr=["BASIS_APPROVAL"],
                      read=["case/elements.csv", "case/issues.csv", "case/claims.csv"],
                      out=["questions-draft.csv", "issues-draft.csv", "result.json"], ret="matter.question_review",
                      purpose="예비 쟁점 정리와 엔지니어 질문지 초안 — 사실만 묻고 근거자료·확인 정도를 요청"),
    "answers": dict(code="ANS", module="patent-matter-orchestra", profile="none", role="argument_author", appr=["QUESTION_RELEASE"],
                    read=["case/questions.csv", "case/answers.csv", "case/issues.csv"] + ORIG,
                    out=["answers-summary.md", "facts-draft.csv", "result.json"], ret="matter.issue_update",
                    purpose="엔지니어 답변 정리 — 질문 연결, 확인 정도, 근거자료, 대상별 수치·단위·조건, 추가 질문"),
    "rebuttal": dict(code="REBUT", module="tribunal-rebuttal", profile="scope-confirmation", role="argument_author", appr=["BASIS_APPROVAL"],
                     read=["case/elements.csv", "case/issues.csv", "case/facts.csv", "case/prior_statements.csv"] + ORIG, issue=True,
                     out=["argument.md", "evidence-links.csv", "risks.md", "result.json"], ret="matter.position_review",
                     purpose="쟁점 반박안 — 원본 대조, 구성요소별 반박, 종전 진술 정합성, 불리한 자료"),
    "attack": dict(code="ATK", module="tribunal-rebuttal", profile="scope-confirmation", role="opposing_reviewer", appr=["BASIS_APPROVAL"],
                   read=ORIG, dep=True, out=["attack.md", "result.json"], ret="matter.position_review",
                   purpose="반박안에 대한 상대방·심판관 입장의 공격(원래 초안은 고치지 않음)"),
    "brief": dict(code="BRF", module="patent-matter-orchestra", profile="none", role="argument_author", appr=["POSITION_APPROVAL"],
                  read=["case/issues.csv", "case/assertions.csv", "case/facts.csv", "case/citations.csv", "case/questions.csv",
                        "case/answers.csv", "reviews"],
                  out=["brief.md", "result.json"], ret="matter.brief_review",
                  purpose="대리인 전달 요지서 — 요지·대상·기술 설명·쟁점별 주장·증거·확인 사항·부탁할 판단·미확인"),
    "brief-attack": dict(code="BRFATK", module="patent-matter-orchestra", profile="none", role="opposing_reviewer", appr=["POSITION_APPROVAL"],
                         read=ORIG, dep=True, out=["attack.md", "result.json"], ret="matter.brief_review",
                         purpose="요지서를 상대방 대리인 입장에서 공격(원래 초안은 고치지 않음)"),
    "counsel-review": dict(code="CRV", module="patent-matter-orchestra", profile="none", role="argument_author",
                           appr=["COUNSEL_BRIEF_RELEASE"], read=["artifacts", "case/citations.csv", "case/facts.csv"] + ORIG,
                           out=["review.md", "result.json"], ret="matter.review_reply",
                           purpose="대리인 서면 검수 — 숫자·인용 면수·판례·당사자·부호·단정 표현·쟁점 누락, 수정 요청과 의견 구분"),
    "counsel-check": dict(code="CRVCHK", module="patent-matter-orchestra", profile="none", role="evidence_checker",
                          appr=["COUNSEL_BRIEF_RELEASE"], read=["case/citations.csv", "case/facts.csv"] + ORIG, dep=True,
                          out=["crosscheck.md", "result.json"], ret="matter.review_reply",
                          purpose="검수 의견표의 숫자·인용·면수를 원본과 다시 대조(의견표는 고치지 않음)"),
    "hearing": dict(code="HRG", module="tribunal-rebuttal", profile="scope-confirmation", role="argument_author",
                    appr=["BASIS_APPROVAL", "POSITION_APPROVAL"], read=["case/assertions.csv", "case/evidence.csv", "reviews"] + ORIG,
                    out=["hearing-qa.md", "evidence-admission.md", "result.json"], ret="matter.tribunal_package",
                    purpose="구술심리 진술 요지·예상 문답·증거인부 초안"),
    "research": dict(code="RSCH", module="patent-orchestra", profile="prior_art", role="public_researcher",
                     appr=["BASIS_APPROVAL", "PUBLIC_SCOPE_RELEASE"], read=[], outbox=True,
                     out=["search-log.csv", "result.json"], ret="matter.evidence_review",
                     purpose="승인된 공개 조사 요청서 범위의 공개 문헌 탐색 — 문헌번호·공개일·문단·확인 수준"),
    "construe": dict(code="CONS", module="patent-matter-orchestra", profile="claim-construction", role="argument_author", appr=[],
                     read=["case/claims.csv", "case/elements.csv", "case/issues.csv", "case/prior_statements.csv"] + ORIG,
                     deep="claim-construction", dep_optional=True,
                     out=["construction.json", "construe-check.md", "chart_construed.json", "impact.md", "result.json"],
                     ret="matter.basis_review",
                     purpose="청구범위 정밀 해석(31편 절차) — 다툼 있는 용어 선정, 내부 증거 순서의 근거, 특수 형식 점검, "
                             "해석표 JSON·construe_check, 구성요소 원장 반영과 영향 보고"),
    "essence": dict(code="ESS", module="patent-matter-orchestra", profile="invention-essence", role="argument_author", appr=[],
                    read=["case/claims.csv", "case/elements.csv", "case/issues.csv", "case/facts.csv",
                          "case/prior_statements.csv"] + ORIG,
                    deep="invention-essence", dep_optional=True,
                    out=["essence.md", "design_input.json", "da_report.md", "result.json"], ret="matter.position_review",
                    purpose="발명의 본질 심층 분석(32편 절차) — 과제해결원리와 핵심·주변 한정 구분, 대상의 차이를 변경안으로 적어 "
                            "문언 → 균등 제한 법리 → 균등 판단 순 평가(design_around_eval)"),
}


def _files(ws, rels):
    out = []
    for r in rels:
        p = ws / r
        if p.is_file():
            out.append(r)
        elif p.is_dir():
            out += sorted(x.relative_to(ws).as_posix() for x in p.rglob("*") if x.is_file() and x.name != ".gitkeep")
    return out


def _pick(roles, role, avoid_family=None):
    names = roles.get("roles", {}).get(role, [])
    if avoid_family:
        for n in names:
            if roles["profiles"].get(n, {}).get("family") != avoid_family:
                return n
    return names[0] if names else "UNASSIGNED"


def make(ws, stage, issues=(), depends=None, outbox=None, profile=None, retry=None, mode="two-cli"):
    ws = Path(ws).resolve()
    if retry:
        tp = ws / "tasks" / (retry + ".json")
        t = read_json(tp)
        n = int(t["attempt_id"].split("-")[1]) + 1
        prev = t["attempt_id"]
        t.update(attempt_id="attempt-{:03d}".format(n), retry_of=prev,
                 write_scope=["work/{}/attempt-{:03d}".format(t["task_id"], n)])
        write_json(tp, t)
        return tp, t
    if stage not in PRESETS:
        raise SystemExit("모르는 단계: {} (가능: {})".format(stage, ", ".join(PRESETS)))
    p = PRESETS[stage]
    if p.get("issue") and not issues:
        raise SystemExit("--issue I-00N 이 필요합니다")
    if p.get("dep") and not depends:
        raise SystemExit("--depends <앞 작업 ID> 가 필요합니다")
    if p.get("outbox") and not outbox:
        raise SystemExit("--outbox public-transfer/outbox/<요청서> 가 필요합니다")
    deep = None
    if p.get("deep") and len(read_csv_rows(ws / "case" / "elements.csv")) == 0:
        raise SystemExit("case/elements.csv에 구성요소가 없습니다 — S1 분해 초안을 먼저 반영(apply_draft)한 뒤 정밀 분석을 시작하세요.")
    if p.get("deep"):
        dec = deep_analysis.latest(ws, p["deep"], issues[0] if issues else None)
        if dec is None:
            raise SystemExit("먼저 사용자에게 물어 답을 기록하세요: python tools/deep_analysis.py suggest . → "
                             "record . --kind {} --answer yes|no --by <사람> --quote \"<답>\"".format(p["deep"]))
        if dec.get("answer") != "yes":
            raise SystemExit("사용자가 필요 없다고 답했습니다({} · {}). 다시 하려면 사용자에게 다시 묻고 새로 기록하세요.".format(
                dec["decision_id"], dec.get("answer_quote", "")))
        deep = {"kind": p["deep"], "decision_id": dec["decision_id"], "kit": deep_analysis.KINDS[p["deep"]]["kit"]}
    matter = read_json(ws / "case" / "matter.json")
    roles = read_json(ws / "config" / "roles.json")
    n = 1 + sum(1 for x in (ws / "tasks").glob("T-{}-*.json".format(p["code"])))
    tid = "T-{}-{:03d}".format(p["code"], n)
    read = list(p["read"])
    avoid = None
    if depends:
        d = read_json(ws / "tasks" / (depends + ".json"))
        read.insert(0, d["write_scope"][0])
        avoid = roles["profiles"].get(d["assignment"]["agent_profile"], {}).get("family")
    if outbox:
        read = [outbox]
    if deep:
        der = "derived/{}-{}.json".format(tid, "ledger" if p["deep"] == "claim-construction" else "design-skeleton")
        if p["deep"] == "claim-construction":
            write_json(ws / der, deep_analysis.ledger(ws))
        else:
            chart = None
            if depends:
                cp = ws / read[0] / "chart_construed.json"
                chart = read_json(cp) if cp.is_file() else None
            write_json(ws / der, deep_analysis.design_input(ws, chart, issues[0] if issues else None))
        read.insert(0, der)
    files = _files(ws, read)
    if not files:
        raise SystemExit("읽을 파일이 없습니다 — 기록을 record/originals/ 에 넣었는지 확인: " + ", ".join(read))
    sid = "SNAP-{}-A1".format(tid)
    snapshot.make(ws, sid, files)
    proc = matter.get("procedure")
    prof = profile or p["profile"]
    if p["module"] == "tribunal-rebuttal" and not profile:
        prof = "invalidation" if proc == "invalidation_trial" else "scope-confirmation"
    t = {"schema_version": "1.0", "task_id": tid, "attempt_id": "attempt-001", "matter_id": matter["matter_id"],
         "module": p["module"], "profile": prof, "purpose": p["purpose"], "issue_ids": list(issues),
         "input_snapshot": sid, "requires_approvals": list(p["appr"]),
         "assignment": {"role": p["role"], "agent_profile": _pick(roles, p["role"], avoid), "execution_mode": mode},
         "depends_on": [depends] if depends else [], "read_scope": read,
         "write_scope": ["work/{}/attempt-001".format(tid)], "required_outputs": p["out"],
         "network_policy": "public_only" if stage == "research" else "approved_internal_analysis_only",
         "external_search": stage == "research", "return_to": p["ret"], "module_version": "0.1.0"}
    if deep:
        t["deep_analysis"] = deep
        if issues:
            t["return_to"] = "matter.position_review"
    tp = ws / "tasks" / (tid + ".json")
    write_json(tp, t)
    return tp, t


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="단계별 작업지시서 만들기")
    ap.add_argument("workspace")
    ap.add_argument("stage", nargs="?", default="")
    ap.add_argument("--issue", action="append", default=[])
    ap.add_argument("--depends")
    ap.add_argument("--outbox")
    ap.add_argument("--profile", choices=["none", "scope-confirmation", "invalidation", "prior_art", "scope_comparison",
                                          "claim-construction", "invention-essence"])
    ap.add_argument("--retry", metavar="작업ID")
    ap.add_argument("--mode", default="two-cli", choices=["orca", "two-cli", "desktop-cards", "single-agent-sequential"])
    a = ap.parse_args(argv)
    if not a.stage and not a.retry:
        sys.stdout.write("단계: " + ", ".join(PRESETS) + "\n")
        return 1
    tp, t = make(a.workspace, a.stage, a.issue, a.depends, a.outbox, a.profile, a.retry, a.mode)
    rel = tp.relative_to(Path(a.workspace).resolve()).as_posix()
    sys.stdout.write("작업지시서: {} ({} · {} · {} · {})\n".format(rel, t["task_id"], t["attempt_id"], t["module"], t["assignment"]["agent_profile"]))
    if t.get("deep_analysis"):
        sys.stdout.write("정밀 분석: {} (사용자 결정 {}) — 워커 절차는 {}\n".format(
            deep_analysis.KINDS[t["deep_analysis"]["kind"]]["label"], t["deep_analysis"]["decision_id"],
            deep_analysis.KINDS[t["deep_analysis"]["kind"]]["prompt"]))
    sys.stdout.write("다음: python tools/contract_check.py . {} --roles config/roles.json\n".format(rel))
    return 0


if __name__ == "__main__":
    sys.exit(main())
