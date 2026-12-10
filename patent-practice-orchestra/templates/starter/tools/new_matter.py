# -*- coding: utf-8 -*-
"""사건 작업장 만들기 + 패키지 설치 (풀면 저절로 생기지 않습니다 — 이 도구로 만듭니다).

  python tools/new_matter.py <새 사건 작업장 경로> --matter-id M-2027-001
         [--procedure scope_confirmation_trial] [--public-root <공개 조사 작업장 루트>] [--git none|local-only]

하는 일
  1. 대상 폴더가 비어 있고, 어떤 Git 저장소(상위 포함)나 이 패키지 폴더 안이 아닌지 확인
  2. 사건 폴더 틀(case·record/originals·record/internal·derived·snapshots·tasks·work·reviews·approvals·
     artifacts·public-transfer/outbox·releases·audit·config) 생성
  3. 빈 사건 데이터(matter.json 틀, CSV 머리줄, verifications.json·artifacts.json) 생성
  4. 설치: AGENTS.md(작업장용)·CLAUDE.md·.agents/(규칙·스킬)·.claude/skills/(Claude Code용 사본)·
     tools/·schemas/·policies/·prompts/·config/roles.json·legacy-gates.csv 복사
     + 정밀 분석 키트(kits/): 31편 claim-construe·32편 design-around 스킬, 도구 3종, 원래 프롬프트(prompts/deep-…)
  5. --git local-only: 활성 제외 규칙 .gitignore를 넣고 정책을 local-only로(원격은 연결하지 않음)
  6. --public-root: 공개 조사 작업장 루트(사건 ID 없음)와 그 규칙 파일 생성
Git 워크트리는 만들지 않습니다. 모든 작업은 이 폴더 하나에서, 작업별 출력 폴더(work/<작업>/<시도>/)로 나눕니다.
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PKG, utf8, write_json  # noqa: E402
from workspace_preflight import DIRS, find_git_root  # noqa: E402

EXTRA_DIRS = ["record/internal", "public-transfer/outbox", "config", "tasks/cards", "decisions"]
HEADERS = {
    "deadlines.csv": "deadline_id,action,due_at,timezone,source_ref,completion_status,confirmed_by",
    "claims.csv": "claim_id,version,text_ref,basis_status,approval_id",
    "elements.csv": "element_id,claim_version_ref,text_span,description_ref,figure_ref",
    "issues.csv": "issue_id,type,question,status,owner,element_ids",
    "legacy_ids.csv": "new_id,legacy_id,legacy_scheme,cited_in,note",
    "assertions.csv": "assertion_id,issue_id,statement,statement_type,proposed_position",
    "questions.csv": "question_id,issue_id,question,recipient_role,requested_evidence,status,version",
    "answers.csv": "answer_id,question_id,respondent,answered_at,answer,confidence,evidence_ids",
    "facts.csv": "fact_id,subject_id,property,value,unit,conditions,statement_type,source",
    "evidence.csv": "evidence_id,title,original_ref,access_class,version",
    "citations.csv": "citation_id,document_id,locator,quote_ref,verification_ref",
    "caselaw.csv": "caselaw_id,point,status,note",
    "prior_statements.csv": "statement_id,related_matter_id,source_ref,premise,affected_issue_id",
    "links.csv": "from_id,relation,to_id,version_ref",
}
TOOLS = ["common.py", "workspace_preflight.py", "snapshot.py", "new_task.py", "contract_check.py",
         "result_check.py", "approval_check.py", "apply_draft.py", "transfer_gate.py", "run_adapter.py",
         "deid_scan.py", "deep_analysis.py"]
KITS = {  # 정밀 분석 두 가지 — 31편·32편 키트에서 스킬·도구·프롬프트를 함께 설치(규칙은 설치하지 않음: 묻고 나서만 쓰기 때문)
    "claim-construction": dict(skill="claim-construe", tools=["construe_check.py", "apply_to_ledger.py"],
                               prompts="deep-claim-construction"),
    "design-around": dict(skill="design-around", tools=["design_around_eval.py"], prompts="deep-design-around"),
}


def _inside(child, parent):
    try:
        Path(child).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def create(target, matter_id, procedure="scope_confirmation_trial", public_root=None, git="none"):
    ws = Path(target).resolve()
    if ws.exists() and any(ws.iterdir()):
        raise SystemExit("대상 폴더가 비어 있지 않습니다 — 새 폴더 경로를 주세요: " + str(ws))
    if _inside(ws, PKG):
        raise SystemExit("패키지 폴더 안에는 사건 작업장을 만들 수 없습니다. 패키지 밖 경로를 주세요.")
    repo = find_git_root(ws.parent if not ws.exists() else ws)
    if repo is not None:
        raise SystemExit("Git 저장소 안입니다({}). 사건 작업장은 저장소 밖 독립 폴더에 만듭니다.".format(repo))
    if public_root and (_inside(public_root, ws) or _inside(ws, public_root)):
        raise SystemExit("공개 조사 작업장과 사건 작업장은 서로 안에 둘 수 없습니다.")
    for d in DIRS + EXTRA_DIRS:
        (ws / d).mkdir(parents=True, exist_ok=True)
    write_json(ws / "WORKSPACE.json", {"kind": "case-workspace", "matter_id": matter_id, "synthetic": False})
    write_json(ws / "case" / "matter.json", {
        "matter_id": matter_id, "synthetic": False, "procedure": procedure,
        "jurisdiction": "<채우기: 예) KR 특허심판원>",
        "objective": "<채우기: 이 절차에서 구하는 결론 한 문장>",
        "party_roles": [{"party": "<채우기: 우리 측>", "role": "<채우기: 청구인/피청구인/출원인 등>"},
                        {"party": "<채우기: 상대방>", "role": "<채우기>"}],
        "related_matter_ids": [],
        "confidential_terms": ["<채우기: 반출 금지어 — 제품 코드·내부 과제명 등>"],
        "policy_profile": {"git_policy": git,
                           "allowed_services": ["<채우기: 회사가 허용한 내부 분석 서비스 이름>"],
                           "public_services": ["<채우기: 공개 조사에만 쓰는 서비스 이름>"],
                           "external_search_default": False}})
    for name, head in HEADERS.items():
        with open(ws / "case" / name, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(head.split(","))
    write_json(ws / "case" / "verifications.json", [])
    write_json(ws / "case" / "artifacts.json", [])
    # 설치
    shutil.copy2(PKG / "config" / "workspace-AGENTS.md", ws / "AGENTS.md")
    (ws / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    shutil.copytree(PKG / ".agents", ws / ".agents")
    shutil.copytree(PKG / ".agents" / "skills", ws / ".claude" / "skills")
    (ws / "tools").mkdir()
    for t in TOOLS:
        shutil.copy2(PKG / "tools" / t, ws / "tools" / t)
    for d in ("schemas", "policies", "prompts"):
        shutil.copytree(PKG / d, ws / d)
    for kit, k in KITS.items():
        src = PKG / "kits" / kit
        for dst in (ws / ".agents" / "skills", ws / ".claude" / "skills"):
            shutil.copytree(src / ".agents" / "skills" / k["skill"], dst / k["skill"])
        for t in k["tools"]:
            shutil.copy2(src / "tools" / t, ws / "tools" / t)
        shutil.copytree(src / "prompts", ws / "prompts" / k["prompts"])
    shutil.copy2(PKG / "config" / "roles.example.json", ws / "config" / "roles.json")
    shutil.copy2(PKG / "config" / "legacy-gates.csv", ws / "config" / "legacy-gates.csv")
    shutil.copy2(PKG / "config" / "public-precedents.txt", ws / "config" / "public-precedents.txt")
    if git == "local-only":
        shutil.copy2(PKG / "config" / "case-workspace.gitignore", ws / ".gitignore")
    if public_root:
        pr = Path(public_root).resolve()
        pr.mkdir(parents=True, exist_ok=True)
        if not (pr / "AGENTS.md").exists():
            shutil.copy2(PKG / "config" / "public-AGENTS.md", pr / "AGENTS.md")
            (pr / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    return ws


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="사건 작업장 만들기와 패키지 설치")
    ap.add_argument("target")
    ap.add_argument("--matter-id", required=True)
    ap.add_argument("--procedure", default="scope_confirmation_trial",
                    choices=["examination", "scope_confirmation_trial", "invalidation_trial",
                             "infringement_litigation", "appeal", "other"])
    ap.add_argument("--public-root")
    ap.add_argument("--git", default="none", choices=["none", "local-only"])
    a = ap.parse_args(argv)
    ws = create(a.target, a.matter_id, a.procedure, a.public_root, a.git)
    out = ["사건 작업장을 만들고 패키지를 설치했습니다: " + str(ws),
           "다음 순서:",
           "  1) 원본 기록을 record/originals/ 에, 사내 메모를 record/internal/ 에 넣기",
           "  2) config/roles.json 의 서비스 이름을 matter.json policy_profile 과 맞추기",
           "  3) 이 폴더에서 Claude Code(또는 Codex)를 켜고 prompts/02-사건정보-채우기.md 붙여 넣기",
           "  4) python tools/workspace_preflight.py . --roles config/roles.json  → 실패 0 확인"]
    if a.git == "local-only":
        out.append("  ※ local-only: git init 은 직접 하되 원격(remote)은 연결하지 않습니다.")
    if a.public_root:
        out.append("공개 조사 작업장 루트: " + str(Path(a.public_root).resolve()) + " (사건 ID 없음)")
    sys.stdout.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
