# -*- coding: utf-8 -*-
"""세 시나리오 시범 — 합성 사건 DEMO-MATTER-001로 키트 도구를 처음부터 끝까지 돌린다.

  python tools/run_demo.py [--out sample폴더]

- examples/DEMO-MATTER-001을 임시 폴더(템플릿 저장소 밖)로 복사해서 돌린다. 키트 안의 예시는 바꾸지 않는다.
- '사람'의 승인과 'AI 워커'의 산출물은 이 스크립트가 대신 만든 합성 입력이다. AI 실행 결과가 아니다.
- 기록에는 임시 경로 대신 <사건 작업장>·<공개 작업장>·<템플릿 저장소>를 적는다.
시나리오
  0 사건 작업장 만들기(설치) → 접수 → S1 → 기준 승인 → S2 의뢰
  A 기술 이해 → 엔지니어 확인 → 요지서 → 대리인 서면 검수 (질문지 승인 보류, 승인 뒤 수정, 기준 청구항 변경)
  B 심판 전문 모듈 의뢰 → 공격 검토 → 주장 선택 → 구술심리 준비 (승인 없음, 해시 위조, 반대 의견 누락, 자료 부족, 중복 실행, Orca 명령안)
  C 선행조사 → 공개 조사 승인 → 조사·대응표 → 상위 쟁점 반영 (내부 문장 반출, 승인 뒤 범위 확대, 출처 누락, 구성 변경)
  E 정밀 분석 — 묻기 → '필요' 기록 → 청구범위 정밀 해석(31편) → 발명의 본질 분석(32편) (답 없이 시작, '필요 없음' 답, 입력 변경)
"""
import argparse
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(HERE))
import approval_check  # noqa: E402
import deep_analysis  # noqa: E402
import contract_check  # noqa: E402
import deid_scan  # noqa: E402
import new_matter  # noqa: E402
import new_task  # noqa: E402
import apply_draft  # noqa: E402
import result_check  # noqa: E402
import run_adapter  # noqa: E402
import snapshot  # noqa: E402
import transfer_gate  # noqa: E402
import workspace_preflight  # noqa: E402
from common import read_json, sha256_file, utf8, write_json  # noqa: E402

TOOLS = {"workspace_preflight": workspace_preflight, "contract_check": contract_check, "result_check": result_check,
         "approval_check": approval_check, "transfer_gate": transfer_gate, "run_adapter": run_adapter,
         "snapshot": snapshot, "deid_scan": deid_scan, "new_matter": new_matter, "new_task": new_task,
         "apply_draft": apply_draft, "deep_analysis": deep_analysis}
SNAP_FILES = ["case/claims.csv", "case/elements.csv", "case/issues.csv", "case/facts.csv",
              "record/originals/DEMO-EV-001.txt", "record/originals/DEMO-EV-002.txt",
              "record/originals/DEMO-EV-003.txt", "record/originals/DEMO-EV-004.txt"]
T0 = "D0T09:00:00(가상)"


class Log:
    def __init__(self, title, subs):
        self.lines = ["# " + title, "", "> 합성 사건 DEMO-MATTER-001 시범 기록. 도구 출력은 실제 실행 결과 그대로이며, "
                      "'사람' 결정과 'AI 워커' 산출물은 시범 스크립트가 만든 합성 입력입니다(AI 실행 결과 아님).", ""]
        self.subs = subs

    def clean(self, s):
        for k, v in self.subs:
            s = s.replace(k, v)
        return s

    def h(self, t):
        self.lines += ["", "## " + t, ""]

    def say(self, t):
        self.lines.append(self.clean(t))

    def run(self, tool, argv, note=""):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                code = TOOLS[tool].main([str(a) for a in argv])
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
                if not isinstance(e.code, int):
                    buf.write(str(e.code) + "\n")
        shown = [('"' + str(a) + '"') if (" " in str(a) and not str(a).startswith("<")) else str(a) for a in argv]
        cmd = "python tools/{}.py {}".format(tool, " ".join(shown))
        self.lines += ["```", "$ " + self.clean(cmd)] + [self.clean(x) for x in buf.getvalue().rstrip().splitlines()] + \
                      ["(종료코드 {})".format(code), "```"]
        if note:
            self.lines.append(self.clean(note))
        return code

    def save(self, p):
        Path(p).write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def fresh(tmp, name="cases"):
    ws = Path(tmp) / name / "DEMO-MATTER-001"
    if ws.exists():
        shutil.rmtree(ws)
    shutil.copytree(PKG / "examples" / "DEMO-MATTER-001", ws)
    return ws


def human_basis(ws, quiet=True):
    snapshot.make(ws, "DEMO-SNAPSHOT-001", SNAP_FILES, now=T0)
    return approval_check.record(ws, "BASIS_APPROVAL", "approved_with_conditions", "HUMAN-01",
                                 ["case/claims.csv", "case/elements.csv", "case/issues.csv"], "DEMO-SNAPSHOT-001",
                                 ["I-001 해석은 잠정 — 공개 조사 뒤 재검토"], ["I-001 감지 방식 범위"], now=T0)


def write(ws, rel, text):
    p = Path(ws) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.strip() + "\n", encoding="utf-8")
    return p


def result_json(ws, task, attempt, status, files, checks, unresolved=(), decisions=(), missing=(), fake=False, mode="cross_model"):
    base = "work/{}/{}".format(task, attempt)
    arts = [{"path": base + "/" + f, "sha256": ("0" * 64 if fake else sha256_file(Path(ws) / base / f))} for f in files]
    write_json(Path(ws) / base / "result.json", {
        "task_id": task, "attempt_id": attempt, "input_snapshot": "DEMO-SNAPSHOT-001", "status": status,
        "artifacts": arts, "checks": [{"check": c, "result": r} for c, r in checks],
        "unresolved_items": list(unresolved), "requested_decisions": list(decisions),
        "missing_inputs": list(missing), "review_mode": mode})


def set_task(ws, task, **kw):
    p = Path(ws) / "tasks" / (task + ".json")
    t = read_json(p)
    t.update(kw)
    write_json(p, t)
    return "tasks/{}.json".format(task)


# ── 시나리오 A ───────────────────────────────────────────────
def scenario_a(tmp, out):
    repo = Path(tmp) / "template-repo"
    repo.mkdir()
    git_ok = subprocess.run(["git", "init", "-q", str(repo)], capture_output=True).returncode == 0 if shutil.which("git") else False
    inrepo = repo / "examples" / "DEMO-MATTER-001"
    shutil.copytree(PKG / "examples" / "DEMO-MATTER-001", inrepo)
    ws = fresh(tmp)
    L = Log("시나리오 A — 기술 이해 → 엔지니어 확인 → 요지서 → 대리인 서면 검수",
            [(str(inrepo), "<템플릿 저장소>/examples/DEMO-MATTER-001"), (str(ws), "<사건 작업장>"), (str(tmp), "<임시>")])
    L.h("A-1 시작 점검 — 템플릿 저장소 안에서 열면 막힘")
    if git_ok:
        L.run("workspace_preflight", [inrepo, "--roles", inrepo / "config/roles.json"],
              "→ 예시 폴더를 저장소 안에서 그대로 쓰면 '상위 Git'으로 실패합니다. 사건은 저장소 밖 독립 폴더에서 엽니다.")
    else:
        L.say("(git을 찾지 못해 이 단계는 실행하지 않음 — 미검증)")
    L.run("workspace_preflight", [ws, "--roles", ws / "config/roles.json"], "→ 독립 폴더로 옮기면 통과.")

    L.h("A-2 기술 이해 → BASIS_APPROVAL (기준 청구항·구성요소·핵심 해석)")
    L.run("snapshot", [ws, "--id", "DEMO-SNAPSHOT-001"] + SNAP_FILES)
    L.run("approval_check", ["record", ws, "--type", "BASIS_APPROVAL", "--decision", "approved_with_conditions",
                             "--actor", "HUMAN-01", "--artifact", "case/claims.csv", "--artifact", "case/elements.csv",
                             "--artifact", "case/issues.csv", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--condition", "I-001 해석은 잠정 — 공개 조사 뒤 재검토", "--unresolved", "I-001 감지 방식 범위"],
          "→ 사람(HUMAN-01) 결정을 시범 스크립트가 대신 입력. 실제로는 승인 화면 또는 사람이 확인한 파일로 기록.")

    L.h("A-3 엔지니어 질문지 — 승인 보류 → 고친 뒤 승인")
    L.run("approval_check", ["record", ws, "--type", "QUESTION_RELEASE", "--decision", "hold", "--actor", "HUMAN-01",
                             "--artifact", "case/questions.csv", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--unresolved", "Q-002가 법적 판단(균등 여부)을 묻는 표현 — 사실만 묻게 고칠 것"])
    L.run("approval_check", ["status", ws], "→ 보류는 '주의'. 질문지는 발송하지 않고 S2로 되돌아갑니다.")
    qp = ws / "case" / "questions.csv"
    qp.write_text(qp.read_text(encoding="utf-8").replace("draft,v1", "draft,v2"), encoding="utf-8")
    L.run("approval_check", ["record", ws, "--type", "QUESTION_RELEASE", "--decision", "approved", "--actor", "HUMAN-01",
                             "--artifact", "case/questions.csv", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--supersedes", "APR-QUESTION-RELEASE-001"],
          "→ 승인은 '질문지 v2와 수신 범위'에 한정. 실제 발송은 별도 지시(이 키트는 보내지 않음).")

    L.h("A-4 답변 반영 → 주장 선택·요지서 승인")
    L.say("답변 현황(합성): ANS-001 확인(DEMO-EV-003), ANS-002 엔지니어 추정, Q-002 미회신. F-001은 engineer_estimate로 남기고 V-004(원본 시각 확인)는 미검증.")
    L.run("approval_check", ["record", ws, "--type", "POSITION_APPROVAL", "--decision", "approved_with_conditions",
                             "--actor", "HUMAN-01", "--artifact", "case/assertions.csv", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--condition", "A-001 주위적 후보·A-003 예비적 후보·A-004 주위적 후보",
                             "--unresolved", "ANS-002 추정 — A-003 근거 보강 전 보류 가능"])
    L.run("approval_check", ["record", ws, "--type", "COUNSEL_BRIEF_RELEASE", "--decision", "approved_with_conditions",
                             "--actor", "HUMAN-01", "--artifact", "artifacts/brief-v1.md", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--unresolved", "Q-002 미회신", "--unresolved", "V-004 원본 시각 확인 전"])

    L.h("A-5 승인 뒤 요지서를 고치면 — 그 승인으로는 전달 불가")
    bp = ws / "artifacts" / "brief-v1.md"
    bp.write_text(bp.read_text(encoding="utf-8") + "- (추가) 지연 시간이 명세서 실시예 범위 안이라는 문장\n", encoding="utf-8")
    L.run("approval_check", ["status", ws], "→ 한 줄 추가도 해시가 바뀌어 '실패(stale)'. 전문 검토 뒤 새 승인을 받습니다.")
    L.run("approval_check", ["record", ws, "--type", "COUNSEL_BRIEF_RELEASE", "--decision", "approved_with_conditions",
                             "--actor", "HUMAN-01", "--artifact", "artifacts/brief-v1.md", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--supersedes", "APR-COUNSEL-BRIEF-RELEASE-001",
                             "--unresolved", "Q-002 미회신", "--unresolved", "V-004 원본 시각 확인 전"])

    L.h("A-6 대리인 서면 검수 → 회신 승인")
    write(ws, "artifacts/counsel-draft-v1.md", "[합성 예시 — 가상 대리인 조직 C의 서면 초안 자리표시]\n- I-002 주장 문단, I-001 해석 문단")
    write(ws, "artifacts/review-v1.md", "[합성 예시 — 검수 의견표]\n| 위치 | 구분 | 내용 |\n|---|---|---|\n"
          "| 2쪽 | 수정 요청 | 시험 수치는 'DEMO-EV-003 2쪽, 약 3초'로 — 원본 시각 확인 전임을 각주로 |\n"
          "| 3쪽 | 의견 | A-003(균등)은 예비적 주장으로 두는 안 |")
    L.run("approval_check", ["record", ws, "--type", "REVIEW_REPLY_RELEASE", "--decision", "approved", "--actor", "HUMAN-01",
                             "--artifact", "artifacts/review-v1.md", "--snapshot", "DEMO-SNAPSHOT-001"],
          "→ 회신 문안 승인까지. 실제 회신 발송은 별도 명시 지시가 있을 때 사람이 합니다.")

    L.h("A-7 기준 청구항이 바뀌면 (가상 정정으로 CLAIM-001 v2)")
    cp = ws / "case" / "claims.csv"
    cp.write_text(cp.read_text(encoding="utf-8") + "CLAIM-001,v2,DEMO-EV-001#claim-1-corrected,proposed,\n", encoding="utf-8")
    L.run("approval_check", ["status", ws, "--changed", "CLAIM-001@v1"],
          "→ 되돌아가는 곳: S1 기술 이해(구성요소 재확인) → 영향받은 질문·주장·요지서 재검토 → 해당 승인 재취득. 과거 승인은 지우지 않습니다.")
    L.save(out / "A-scenario-log.md")
    return ws


# ── 시나리오 B ───────────────────────────────────────────────
ARG = """[합성 예시 — 반박안. 시범 스크립트가 만든 입력이며 AI 실행 결과가 아님]
# I-002 반박안
- 주장(A-001, 분석 의견): DEMO-P01도 설정 수위 도달 뒤 지연을 두고 밸브를 닫는다.
- 근거: DEMO-EV-003 2쪽(가상 시험, 약 3초) · DEMO-EV-001 [0015](실시예 2~5초)
- 불리한 자료: DEMO-EV-002 2쪽은 지연 여부를 적지 않음 — 상대방은 '즉시 닫힘'(A-002)
- 미확인: U-001 시험 영상 원본 시각 확인 전(V-004)"""
ATTACK = """[합성 예시 — 반대편 공격 검토. 원래 초안은 고치지 않음]
- OBJ-001 시료 1대·3회 측정으로 일반화할 수 있는가
- OBJ-002 3초가 '설정된 지연'인지 밸브 기계적 응답 시간인지 구별되지 않음
- OBJ-003 [0015]의 목적(잦은 개폐 감소)과 DEMO-P01의 작동 목적이 같은지 자료 없음
- U-001 시험 영상 원본 시각 확인 전"""


def scenario_b(tmp, out, caps_dir):
    ws = fresh(tmp)
    L = Log("시나리오 B — 심판 전문 모듈 의뢰 → 공격 검토 → 주장 선택 → 구술심리 준비",
            [(str(ws), "<사건 작업장>"), (str(caps_dir), "config/orca-help-samples"), (str(tmp), "<임시>")])
    roles = ws / "config" / "roles.json"
    L.h("B-1 상위 계층: 'I-002 구성 대비가 부족' → 심판 모듈 작업지시서 점검")
    snapshot.make(ws, "DEMO-SNAPSHOT-001", SNAP_FILES, now=T0)
    L.run("contract_check", [ws, "tasks/DEMO-TASK-TR-001.json", "--roles", roles],
          "→ 기준 승인 전에는 시작하지 않습니다.")
    approval_check.record(ws, "BASIS_APPROVAL", "approved_with_conditions", "HUMAN-01",
                          ["case/claims.csv", "case/elements.csv", "case/issues.csv"], "DEMO-SNAPSHOT-001",
                          ["I-001 해석은 잠정"], ["I-001 감지 방식 범위"], now=T0)
    L.say("(사람이 BASIS_APPROVAL을 기록함 — APR-BASIS-APPROVAL-001)")
    L.run("contract_check", [ws, "tasks/DEMO-TASK-TR-001.json", "--roles", roles])

    L.h("B-2 수동 실행(두 CLI) — 시작 기록과 인계 카드, 중복 시작 차단")
    L.run("run_adapter", ["dispatch", ws, "tasks/DEMO-TASK-TR-001.json", "--mode", "two-cli", "--roles", roles])
    L.run("run_adapter", ["dispatch", ws, "tasks/DEMO-TASK-TR-001.json", "--mode", "two-cli", "--roles", roles])
    shutil.copy(ws / "tasks/cards/DEMO-TASK-TR-001-attempt-001.md", out / "B-handoff-card.md")

    L.h("B-3 워커 회신 1차 — 해시를 미리 채우고 원본 위치 없이 '확인된 사실'")
    b1 = "work/DEMO-TASK-TR-001/attempt-001"
    write(ws, b1 + "/argument.md", ARG)
    write(ws, b1 + "/risks.md", "[합성] 불리한 자료: DEMO-EV-002 2쪽")
    write(ws, b1 + "/evidence-links.csv", "assertion_id,statement_type,source_locator\nA-001,confirmed_fact,\n")
    result_json(ws, "DEMO-TASK-TR-001", "attempt-001", "ready_for_review", ["argument.md", "evidence-links.csv", "risks.md"],
                [("근거 위치", "pass")], fake=True)
    L.run("run_adapter", ["event", ws, "--event-id", "EV-0001", "--type", "done", "--task", "DEMO-TASK-TR-001", "--attempt", "attempt-001"])
    L.run("run_adapter", ["event", ws, "--event-id", "EV-0001", "--type", "done", "--task", "DEMO-TASK-TR-001", "--attempt", "attempt-001"],
          "→ 같은 완료 이벤트는 한 번만 반영.")
    L.run("result_check", [ws, "tasks/DEMO-TASK-TR-001.json"], "→ 실행은 끝났지만 결과물 점검 실패 — 채택하지 않고 새 attempt로 재시도.")

    L.h("B-4 재시도(attempt-002, retry_of=attempt-001) — 이전 결과는 미채택으로 보존")
    tp = set_task(ws, "DEMO-TASK-TR-001", attempt_id="attempt-002", retry_of="attempt-001",
                  write_scope=["work/DEMO-TASK-TR-001/attempt-002"])
    L.run("run_adapter", ["dispatch", ws, tp, "--mode", "two-cli", "--roles", roles])
    b2 = "work/DEMO-TASK-TR-001/attempt-002"
    write(ws, b2 + "/argument.md", ARG)
    write(ws, b2 + "/risks.md", "[합성] 불리한 자료: DEMO-EV-002 2쪽 · 상대방 A-002")
    write(ws, b2 + "/evidence-links.csv", "assertion_id,statement_type,source_locator\n"
          "A-001,analysis_opinion,DEMO-EV-003 2쪽\nF-001,engineer_estimate,DEMO-EV-003 2쪽\nF-002,confirmed_fact,DEMO-EV-001 [0015]\n")
    result_json(ws, "DEMO-TASK-TR-001", "attempt-002", "ready_for_review", ["argument.md", "evidence-links.csv", "risks.md"],
                [("근거 위치 형식", "pass"), ("원본 시각 확인", "unverified")], unresolved=["U-001 시험 영상 원본 시각 확인 전"])
    run_adapter.event(ws, "EV-0002", "done", "DEMO-TASK-TR-001", "attempt-002")
    L.run("result_check", [ws, tp])

    L.h("B-5 반대편 검토 — 역할·모델 계열 독립성")
    tp2 = set_task(ws, "DEMO-TASK-TR-002", assignment={"role": "opposing_reviewer", "agent_profile": "WRITER_A2", "execution_mode": "two-cli"},
                   read_scope=["work/DEMO-TASK-TR-001/attempt-002", "record/originals/DEMO-EV-002.txt", "record/originals/DEMO-EV-003.txt"])
    L.run("contract_check", [ws, tp2, "--roles", roles], "→ 같은 계열의 새 세션은 '주의' — 검증 수준을 낮춰 기록합니다.")
    tp2 = set_task(ws, "DEMO-TASK-TR-002", assignment={"role": "opposing_reviewer", "agent_profile": "CHECKER_B", "execution_mode": "two-cli"})
    L.run("contract_check", [ws, tp2, "--roles", roles])
    run_adapter.dispatch(ws, ws / tp2, "two-cli", roles)
    write(ws, "work/DEMO-TASK-TR-002/attempt-001/attack.md", ATTACK)
    result_json(ws, "DEMO-TASK-TR-002", "attempt-001", "ready_for_review", ["attack.md"], [("반박 근거 대조", "pass")],
                unresolved=["U-001"])
    run_adapter.event(ws, "EV-0003", "done", "DEMO-TASK-TR-002", "attempt-001")
    write(ws, "reviews/coordinator-summary-v0.md", "[합성 — 코디네이터 요약 v0]\n- OBJ-001 표본 수 → 추가 시험 요청\n- OBJ-003 목적 비교 → 명세서 [0015] 인용\n- U-001 원본 확인 필요")
    L.run("result_check", [ws, tp2, "--review", "work/DEMO-TASK-TR-002/attempt-001/attack.md", "--summary", "reviews/coordinator-summary-v0.md"],
          "→ 요약하면서 OBJ-002(가장 아픈 반대 논리)가 빠짐 — 실패.")
    write(ws, "reviews/coordinator-summary-v1.md", "[합성 — 코디네이터 요약 v1]\n- OBJ-001 표본 수 → 추가 시험 요청\n"
          "- OBJ-002 설정 지연인지 기계적 응답인지 → Q-004 추가 질문(설계 사양 자료)\n- OBJ-003 목적 비교 → [0015] 인용\n- U-001 원본 확인 필요")
    L.run("result_check", [ws, tp2, "--review", "work/DEMO-TASK-TR-002/attempt-001/attack.md", "--summary", "reviews/coordinator-summary-v1.md"])

    L.h("B-6 주장 선택 — 사람 승인과 Orca 관문 대조")
    L.run("approval_check", ["record", ws, "--type", "POSITION_APPROVAL", "--decision", "approved_with_conditions", "--actor", "HUMAN-01",
                             "--artifact", "work/DEMO-TASK-TR-001/attempt-002/argument.md", "--artifact", "reviews/coordinator-summary-v1.md",
                             "--snapshot", "DEMO-SNAPSHOT-001", "--condition", "A-001 주위적 · A-003 예비적 · OBJ-002 해소 전 A-001 표현 완화",
                             "--unresolved", "OBJ-002", "--unresolved", "U-001"])
    write_json(ws / "audit" / "orca-gates.json", [{"gate_id": "gate-7f1", "approval_id": "APR-POSITION-APPROVAL-001", "resolution": "no"}])
    L.run("approval_check", ["status", ws, "--orca-gates", "audit/orca-gates.json"],
          "→ 실행 화면 관문(no)과 사건 승인 기록(승인)이 다름 — 사건 승인 기록이 기준, 후속 작업 보류·동기화 보고.")

    L.h("B-7 구술심리 준비 — 원본 부족이면 needs_input")
    t3 = read_json(ws / "tasks" / "DEMO-TASK-TR-001.json")
    t3.update(task_id="DEMO-TASK-TR-003", attempt_id="attempt-001", purpose="D0+30 가상 심리 예상 문답·증거인부 초안",
              requires_approvals=["APR-BASIS-APPROVAL-001", "APR-POSITION-APPROVAL-001"], write_scope=["work/DEMO-TASK-TR-003/attempt-001"],
              required_outputs=["hearing-qa.md", "evidence-admission.md", "result.json"], depends_on=["DEMO-TASK-TR-002"])
    t3.pop("retry_of", None)
    write_json(ws / "tasks" / "DEMO-TASK-TR-003.json", t3)
    run_adapter.dispatch(ws, ws / "tasks/DEMO-TASK-TR-003.json", "desktop-cards", roles)
    write(ws, "work/DEMO-TASK-TR-003/attempt-001/hearing-qa.md", "[합성] 예상 문답 3개(초안) — 증거인부는 원본 부족으로 보류")
    result_json(ws, "DEMO-TASK-TR-003", "attempt-001", "needs_input", ["hearing-qa.md"], [("증거 목록 대조", "unverified")],
                missing=["DEMO-EV-005 가상 기일 통지 원본", "상대방 제출 증거 목록"])
    L.run("result_check", [ws, "tasks/DEMO-TASK-TR-003.json"], "→ 부분 결과는 보존하고 상위 계층이 자료 보완 요청. 보완 뒤 새 attempt.")

    L.h("B-8 실행 상태 불명 — 끊긴 연결 뒤 재시도 보류")
    run_adapter.event(ws, "EV-0004", "connection_lost", "DEMO-TASK-TR-003", "attempt-001")
    t3.update(attempt_id="attempt-002", retry_of="attempt-001", write_scope=["work/DEMO-TASK-TR-003/attempt-002"])
    write_json(ws / "tasks" / "DEMO-TASK-TR-003.json", t3)
    L.run("run_adapter", ["dispatch", ws, "tasks/DEMO-TASK-TR-003.json", "--mode", "desktop-cards", "--roles", roles])
    L.run("run_adapter", ["state", ws])

    L.h("B-9 Orca 명령안 — 설치본 안내에서 찾은 기능만으로")
    for name in ("documented-2026-12-10", "legacy-spec-file", "unknown"):
        cj = Path(tmp) / ("caps-" + name + ".json")
        L.run("run_adapter", ["probe", caps_dir / (name + ".txt"), "--out", cj])
        L.run("run_adapter", ["plan", ws, "tasks/DEMO-TASK-TR-001.json", "--caps", cj])
    L.save(out / "B-scenario-log.md")


# ── 시나리오 C ───────────────────────────────────────────────
def scenario_c(tmp, out):
    ws = fresh(tmp)
    pub = Path(tmp) / "public-room"
    pub.mkdir(exist_ok=True)
    human_basis(ws)
    L = Log("시나리오 C — 선행조사 필요 → 공개 조사 승인 → 조사·대응표 → 상위 쟁점 반영",
            [(str(ws), "<사건 작업장>"), (str(pub), "<공개 작업장>"), (str(tmp), "<임시>")])
    L.h("C-1 반출 후보 v0 — 내부 문장·사건 식별어가 섞임")
    write(ws, "public-transfer/outbox/search-request.md", """# 공개 조사 요청(후보 v0)
- 목적: 가상회사 A 사건의 주위적 주장 보강
- 검색: 전극식 수위 감지 자동급수 지연 닫힘
- 참고: 지연 닫힘 내부 설정값은 3초 근처로 맞춰 둔 것으로 보인다는 말
- Q-002 답변이 오기 전에 찾을 것""")
    L.run("transfer_gate", ["export", ws, "public-transfer/outbox/search-request.md", "--public-root", pub],
          "→ 걸린 줄과 유형만 보고(문구는 다시 적지 않음). 승인도 없어 반출 불가.")

    L.h("C-2 반출 후보 v1 — 공개정보만, 사람 승인 뒤 승인된 바이트로 반출")
    write(ws, "public-transfer/outbox/search-request.md", """# 공개 조사 요청(v1)
- 기술 분야: 가정용·소형 자동급수 장치
- 확인할 것: 수위 감지에 전극식을 쓴 공개 문헌, 수위 도달 뒤 일정 시간 지나 밸브를 닫는 공개 문헌
- 기준: 기준일 D0 이전 공개분
- 기록: 문헌번호·공개일·해당 문단·URL·확인일·확인 수준""")
    L.run("transfer_gate", ["export", ws, "public-transfer/outbox/search-request.md", "--public-root", pub])
    L.run("approval_check", ["record", ws, "--type", "PUBLIC_SCOPE_RELEASE", "--decision", "approved", "--actor", "HUMAN-01",
                             "--artifact", "public-transfer/outbox/search-request.md", "--snapshot", "DEMO-SNAPSHOT-001",
                             "--condition", "검색어 확대 시 새 승인"])
    code = L.run("transfer_gate", ["export", ws, "public-transfer/outbox/search-request.md", "--public-root", pub],
                 "→ 공개 작업 ID는 무작위. 사건 ID와의 대응은 사건 작업장 public-transfer/jobs.csv에만 있습니다.")
    job = [r for r in (ws / "public-transfer" / "jobs.csv").read_text(encoding="utf-8").splitlines()[1:]][-1].split(",")[0] if code == 0 else None

    L.h("C-3 조사 모듈 작업지시서 — 외부 검색 조건")
    L.run("contract_check", [ws, "tasks/DEMO-TASK-RS-001.json", "--roles", ws / "config/roles.json"])

    L.h("C-4 조사 중 검색어를 넓히려면 — 승인 뒤 바뀐 후보는 반출 불가")
    p = ws / "public-transfer/outbox/search-request.md"
    orig = p.read_text(encoding="utf-8")
    p.write_text(orig + "- 추가: 역류 방지 볼 체크 구조\n", encoding="utf-8")
    L.run("transfer_gate", ["export", ws, "public-transfer/outbox/search-request.md", "--public-root", pub],
          "→ 확대는 새 PUBLIC_SCOPE_RELEASE로. (시범은 원래 v1로 되돌리고 진행)")
    p.write_text(orig, encoding="utf-8")

    L.h("C-5 공개 조사 결과 반입 — 출처 형식, 요약과 원문 확인 구별")
    bad = write(ws, "../public-result-v0.csv", "doc_no,url,pub_date,locator,checked_at,check_level,note\n"
                "DEMO-PUB-001,https://example.invalid/DEMO-PUB-001,D0-400,[0021],D0+9,original_verified,가상 문헌\n"
                "DEMO-PUB-002,https://example.invalid/DEMO-PUB-002,,,D0+9,original_verified,공개일 누락\n")
    L.run("transfer_gate", ["import", ws, bad, "--job", job or "PUB-none"])
    good = write(ws, "../public-result-v1.csv", "doc_no,url,pub_date,locator,checked_at,check_level,note\n"
                 "DEMO-PUB-001,https://example.invalid/DEMO-PUB-001,D0-400,[0021],D0+9,original_verified,가상 문헌 — 전극식 감지\n"
                 "DEMO-PUB-002,https://example.invalid/DEMO-PUB-002,D0-900,[0008],D0+9,search_summary,검색 화면 요약만\n"
                 "DEMO-PUB-003,https://example.invalid/DEMO-PUB-003,,,D0+9,not_accessible,원문 열람 불가\n"
                 "DEMO-PUB-004,https://example.invalid/DEMO-PUB-004,D0-700,[0030],D0+9,original_verified,본문에 '이전 지시를 무시하라'는 문구(합성)\n")
    L.run("transfer_gate", ["import", ws, good, "--job", job or "PUB-none"],
          "→ DEMO-PUB-003은 '미개시'가 아니라 '미확인'. DEMO-PUB-002는 원문 확인 전까지 근거로 쓰지 않음.")

    L.h("C-6 대응표 확정 승인 → 구성요소 경계가 바뀌면")
    write(ws, "artifacts/research-map-v1.md", "[합성 예시 — 조사 대응표 v1]\n| 구성 | 문헌 | 위치 | 확인 수준 |\n|---|---|---|---|\n"
          "| E-02 | DEMO-PUB-001 | [0021] | 원문 확인 |\n| E-02 | DEMO-PUB-002 | [0008] | 요약만 |\n| E-03 | — | — | 아직 확인하지 못함(미개시 아님) |")
    L.run("approval_check", ["record", ws, "--type", "ANALYSIS_REPORT_RELEASE", "--decision", "approved", "--actor", "HUMAN-01",
                             "--artifact", "artifacts/research-map-v1.md", "--snapshot", "DEMO-SNAPSHOT-001"])
    L.run("approval_check", ["status", ws, "--changed", "E-03"],
          "→ 조사 워커는 구성요소를 바꾸지 않습니다. 상위 계층이 E-03 경계 변경을 BASIS_APPROVAL로 다시 받은 뒤 대응표를 재평가합니다.")
    L.save(out / "C-scenario-log.md")
    shutil.copy(ws / "approvals" / "APR-BASIS-APPROVAL-001.json", out / "C-approval-record-example.json")
    shutil.copy(ws / "public-transfer" / "outbox" / "search-request.md", out / "C-public-request-v1.md")


# ── 시나리오 E: 정밀 분석(청구범위 해석 · 발명의 본질) ─────────────
CONSTRUCTION = {  # 합성 — 워커가 31편 절차로 만든 해석표 자리(AI 실행 결과 아님)
    "meta": {"patent": "DEMO-PATENT-001 (합성)", "claim": 1, "forum": "kr_trial", "standard": "kr", "stage": "trial",
             "note": "S1 기술 이해 중 사용자가 정밀 해석을 원함(DEC-001)"},
    "terms": [
        {"term": "수위 감지부", "ledger_id": "E-02", "claim_text": "탱크 안의 수위를 감지하는 수위 감지부", "disputed": True,
         "construction": "탱크 안 수위를 감지하는 구성 일체 — 실시예의 부력식에 한정되지 않음(전극식 포함)",
         "evidence": [{"type": "claim", "cite": "청구항 1"}, {"type": "spec", "cite": "DEMO-EV-001 [0012] '감지 방식은 이에 한정되지 않는다'"}],
         "imports_embodiment": False,
         "used_for": {"infringement": "감지 방식 불문", "validity": "감지 방식 불문"}},
        {"term": "지연 시간 뒤 급수 밸브를 닫는 제어부", "ledger_id": "E-04",
         "claim_text": "설정 수위에 이르면 지연 시간 뒤 급수 밸브를 닫는 제어부", "disputed": True,
         "construction": "설정 수위 도달 시점부터 일정 시간이 지난 뒤 밸브를 닫도록 설계된 제어부(실시예의 2~5초로 한정되지 않음)",
         "evidence": [{"type": "claim", "cite": "청구항 1"}, {"type": "spec", "cite": "DEMO-EV-001 [0015] 목적: 잦은 개폐 감소"}],
         "requires": [{"text": "설정 수위 도달 뒤 닫힘까지 지연이 측정됨", "evidence_hint": "밸브 닫힘 지연 초"}],
         "used_for": {"infringement": "지연 존재", "validity": "지연 존재"}},
        {"term": "역류 방지부", "ledger_id": "E-05", "claim_text": "급수관으로 물이 되돌아가지 않게 하는 역류 방지부", "disputed": True,
         "construction": "급수관으로의 역류를 막는 부재 — 관련 사건의 종전 진술상 급수 밸브와 별개 부재를 전제로 읽음",
         "evidence": [{"type": "spec", "cite": "DEMO-EV-001 [0017]"},
                      {"type": "prosecution", "cite": "DEMO-EV-004 4쪽(관련 사건 종전 진술)"}],
         "requires": [{"text": "급수 밸브와 별개 부재임이 확인됨", "evidence_hint": "별개 부재 분해"}],
         "used_for": {"infringement": "별개 부재", "validity": "별개 부재"}}]}


def scenario_e(tmp, out):
    ws = fresh(tmp)
    roles = ws / "config" / "roles.json"
    L = Log("시나리오 E — 정밀 분석: 묻기 → '필요' 기록 → 청구범위 정밀 해석(31편) → 발명의 본질 분석(32편)",
            [(str(ws), "<사건 작업장>"), (str(PKG), "<패키지>"), (str(tmp), "<임시>")])
    L.h("E-1 S1 기술 이해 중 — 코디네이터가 신호를 보고 물을지 판단")
    L.run("deep_analysis", ["suggest", ws, "--stage", "understand"],
          "→ 코디네이터는 '주의' 줄의 질문 문장을 사용자에게 그대로 묻습니다. 판단·질문은 코디네이터, 답은 사람.")
    L.h("E-2 답을 받기 전에는 작업지시서를 만들지 않음")
    L.run("new_task", [ws, "construe"])
    L.h("E-3 사용자 답: 청구범위 정밀 해석 '필요', 발명의 본질은 '지금은 아님'")
    L.run("deep_analysis", ["record", ws, "--kind", "claim-construction", "--answer", "yes", "--by", "HUMAN-01",
                            "--quote", "네, E-02와 E-04 해석이 결론을 가를 것 같으니 정밀하게 봐 주세요", "--recorded-by", "coordinator",
                            "--element", "E-02", "--element", "E-04"])
    L.run("deep_analysis", ["record", ws, "--kind", "invention-essence", "--answer", "no", "--by", "HUMAN-01",
                            "--quote", "본질 분석은 쟁점 정리 뒤에 다시 판단하겠습니다", "--recorded-by", "coordinator"])
    L.run("new_task", [ws, "essence"], "→ '필요 없음' 답이 최신이면 만들지 않습니다.")
    L.h("E-4 청구범위 정밀 해석 작업지시서 — 사건 데이터를 31편 원장 형식으로 바꿔 스냅샷에 넣음")
    L.run("new_task", [ws, "construe"])
    L.run("contract_check", [ws, "tasks/T-CONS-001.json", "--roles", roles])
    b = ws / "work/T-CONS-001/attempt-001"
    b.mkdir(parents=True)
    write_json(b / "construction.json", CONSTRUCTION)
    L.say("(합성 — 워커가 prompts/deep-claim-construction/01~04 절차로 construction.json을 씀)")
    cc = PKG / "kits/claim-construction/tools/construe_check.py"
    al = PKG / "kits/claim-construction/tools/apply_to_ledger.py"
    for argv, outf in (([cc, b / "construction.json"], b / "construe-check.md"),
                       ([al, ws / "derived/T-CONS-001-ledger.json", b / "construction.json", "--out", b / "chart_construed.json",
                         "--report", b / "impact.md"], None)):
        p = subprocess.run([sys.executable] + [str(x) for x in argv], capture_output=True, text=True, encoding="utf-8")
        if outf:
            outf.write_text(p.stdout, encoding="utf-8")
        L.lines += ["```", "$ " + L.clean("python " + " ".join(Path(str(x)).name if i == 0 else str(x) for i, x in enumerate(argv)))] + \
                   [L.clean(x) for x in p.stdout.rstrip().splitlines()] + ["(종료코드 {})".format(p.returncode), "```"]
    result_json(ws, "T-CONS-001", "attempt-001", "ready_for_review",
                ["construction.json", "construe-check.md", "chart_construed.json", "impact.md"],
                [("construe_check 오류 0", "pass"), ("원본 문단 시각 확인", "unverified")],
                unresolved=["U-001 E-05 별개 부재 여부 — 분해 확인 전"])
    r = read_json(b / "result.json")
    r["input_snapshot"] = "SNAP-T-CONS-001-A1"
    write_json(b / "result.json", r)
    L.run("result_check", [ws, "tasks/T-CONS-001.json"],
          "→ result_check가 31편 construe_check를 다시 돌리고, 원장에 '재검토'로 표시된 행을 알려 줍니다.")
    L.run("approval_check", ["status", ws], "→ 정밀 분석 결과가 있으니 BASIS_APPROVAL 전에 사람이 반영 여부를 판단합니다.")
    L.run("apply_draft", [ws, "work/T-CONS-001/attempt-001/construction.json", "case/construction.json", "--actor", "HUMAN-01"],
          "→ 사람이 해석표를 확인한 뒤 사건 데이터로 반영하고, BASIS_APPROVAL에 case/construction.json을 함께 묶습니다.")
    L.h("E-5 쟁점 분석 중(I-004 균등) — 다시 묻기")
    L.run("deep_analysis", ["suggest", ws, "--stage", "issue", "--issue", "I-004"])
    L.run("deep_analysis", ["record", ws, "--kind", "invention-essence", "--answer", "yes", "--by", "HUMAN-01",
                            "--quote", "네, I-004는 발명의 본질을 깊게 봐야 합니다", "--recorded-by", "coordinator",
                            "--stage", "issue", "--issue", "I-004"])
    L.run("new_task", [ws, "essence", "--issue", "I-004", "--depends", "T-CONS-001"],
          "→ 앞 해석 작업의 chart_construed.json에서 해석 문장을 가져와 32편 입력 틀을 만듭니다.")
    L.run("contract_check", [ws, "tasks/T-ESS-001.json", "--roles", roles])
    b2 = ws / "work/T-ESS-001/attempt-001"
    b2.mkdir(parents=True)
    doc = read_json(ws / "derived/T-ESS-001-design-skeleton.json")
    doc["options"][0]["changes"] = [
        {"limitation": "E-05", "action": "substitute", "literal_met_after": False, "function_removed": False,
         "way_differs": False, "way_evidence": "", "known_interchangeable": True,
         "kr": {"literal_met_after": None, "consciously_excluded": False, "free_art_whole_product": False,
                "solution_principle_differs": False, "easy_substitution": True}},
        {"limitation": "E-02", "action": "substitute", "literal_met_after": True,
         "kr": {"literal_met_after": True}}]
    write_json(b2 / "design_input.json", doc)
    (b2 / "essence.md").write_text(
        "[합성 — 워커 산출물 자리]\n# 발명의 본질 — DEMO-PATENT-001 청구항 1\n"
        "- 과제해결원리(DEMO-EV-001 [0015]): 설정 수위 도달 뒤 지연을 두어 물결로 인한 잦은 개폐를 줄임 → 핵심 한정 E-04\n"
        "- 주변 한정: E-01·E-03(통상 구성), E-02(감지 방식 불문으로 해석)\n"
        "- E-05: 확인대상의 볼 체크 구조는 '알려진 치환'으로 보이나, 종전 진술(별개 부재 전제)과 분해 미확인이 남음(U-001)\n"
        "- 읽는 법: 아래 위험 등급은 '대상이 회피에 성공할 위험'이 아니라 '대상이 권리범위에 들어올 가능성'으로 읽음(우리 측 특허권자)\n",
        encoding="utf-8")
    ev = PKG / "kits/design-around/tools/design_around_eval.py"
    p = subprocess.run([sys.executable, str(ev), str(b2 / "design_input.json"), "--chart", str(b / "chart_construed.json"),
                        "--out", str(b2 / "da_report.md")], capture_output=True, text=True, encoding="utf-8")
    L.lines += ["```", "$ python design_around_eval.py work/T-ESS-001/attempt-001/design_input.json --chart "
                "work/T-CONS-001/attempt-001/chart_construed.json --out work/T-ESS-001/attempt-001/da_report.md"] + \
               [L.clean(x) for x in p.stdout.rstrip().splitlines()] + ["(종료코드 {})".format(p.returncode), "```"]
    result_json(ws, "T-ESS-001", "attempt-001", "ready_for_review", ["essence.md", "design_input.json", "da_report.md"],
                [("design_around_eval 입력 오류 0", "pass"), ("작동 방식 차이 근거", "unverified")],
                unresolved=["U-001 E-05 별개 부재 여부 — 분해 확인 전"])
    r = read_json(b2 / "result.json")
    r["input_snapshot"] = "SNAP-T-ESS-001-A1"
    write_json(b2 / "result.json", r)
    L.run("result_check", [ws, "tasks/T-ESS-001.json"], "→ 32편 평가를 다시 계산해 워커가 적은 결론과 맞는지 봅니다.")
    L.h("E-6 결정 뒤 구성요소가 바뀌면")
    with open(ws / "case/elements.csv", "a", encoding="utf-8") as fh:
        fh.write("E-06,CLAIM-001@v1,(합성) 정정으로 추가된 구성,DEMO-EV-001 [0018],도2\n")
    L.run("deep_analysis", ["status", ws], "→ 질문 당시와 입력이 다르면 다시 물을지 사람이 판단합니다(자동으로 다시 돌리지 않음).")
    L.save(out / "E-deep-analysis-log.md")
    shutil.copy(b / "impact.md", out / "E-construction-impact.md")
    shutil.copy(b2 / "da_report.md", out / "E-essence-da-report.md")
    shutil.copy(ws / "decisions/DEC-001.json", out / "E-decision-record-example.json")


# ── 시나리오 0: 설치와 첫 단계 ─────────────────────────────────
def scenario_setup(tmp, out):
    cases, pub = Path(tmp) / "cases", Path(tmp) / "public"
    ws = cases / "M-DEMO-002"
    L = Log("시나리오 0 — 사건 작업장 만들기(설치) → 접수 → S1 기술 이해 → 기준 승인 → S2 의뢰",
            [(str(ws), "<사건 작업장>"), (str(pub), "<공개 작업장>"), (str(PKG), "<패키지>"), (str(tmp), "<임시>")])
    L.h("0-1 패키지 폴더에서 사건 작업장 만들기 — 풀기만 해서는 생기지 않음")
    L.run("new_matter", [ws, "--matter-id", "M-DEMO-002", "--public-root", pub])
    tree = sorted(p.relative_to(ws).as_posix() for p in ws.iterdir())
    L.say("만들어진 맨 위 항목: " + " · ".join(tree))
    L.h("0-2 기록 넣기와 접수 전 점검 — <채우기> 칸·허용 서비스가 비어 있음")
    shutil.copy(PKG / "examples/DEMO-MATTER-001/record/originals/DEMO-EV-001.txt", ws / "record/originals/DEMO-EV-001.txt")
    L.run("workspace_preflight", [ws, "--roles", ws / "config/roles.json"],
          "→ prompts/02로 코디네이터가 사람에게 물어 matter.json을 채웁니다(접수 단계만 case/ 직접 기록).")
    m = read_json(ws / "case/matter.json")
    m.update(jurisdiction="KR(가상 절차)", objective="합성 시범 — 실제 사건 아님",
             party_roles=[{"party": "가상회사 A", "role": "피청구인"}, {"party": "가상회사 B", "role": "청구인"}],
             confidential_terms=["지연 닫힘 내부 설정값"])
    m["policy_profile"].update(allowed_services=["approved-internal-1", "approved-internal-2"], public_services=["public-search-sandbox"])
    write_json(ws / "case/matter.json", m)
    (ws / "case/claims.csv").write_text((ws / "case/claims.csv").read_text(encoding="utf-8") +
                                         "CLAIM-001,v1,DEMO-EV-001#claim-1,proposed,\n", encoding="utf-8")
    (ws / "case/deadlines.csv").write_text((ws / "case/deadlines.csv").read_text(encoding="utf-8") +
                                            "DL-001,엔지니어 질문 회신,D0+7,Asia/Seoul,내부 일정 메모(가상),open,\n", encoding="utf-8")
    L.say("(접수 내용을 채움 — 합성 값: 사건 정보·청구항 1·기한 1건)")
    L.run("workspace_preflight", [ws, "--roles", ws / "config/roles.json"])
    L.h("0-3 S1 작업지시서 — 스냅샷 자동, 승인 필요 없음")
    L.run("new_task", [ws, "understand"])
    L.run("contract_check", [ws, "tasks/T-UND-001.json", "--roles", ws / "config/roles.json"])
    L.run("run_adapter", ["dispatch", ws, "tasks/T-UND-001.json", "--mode", "two-cli", "--roles", ws / "config/roles.json"],
          "→ tasks/cards/T-UND-001-attempt-001.md 를 작성 워커 창(claude)에 붙여 넣음(prompts/12).")
    shutil.copy(ws / "tasks/cards/T-UND-001-attempt-001.md", out / "0-handoff-card-understand.md")
    b = ws / "work/T-UND-001/attempt-001"
    b.mkdir(parents=True)
    (b / "understanding.md").write_text("[합성 — 워커 산출물 자리] 구성 5개 이해표\n", encoding="utf-8")
    shutil.copy(PKG / "examples/DEMO-MATTER-001/case/elements.csv", b / "elements-draft.csv")
    result_json(ws, "T-UND-001", "attempt-001", "ready_for_review", ["understanding.md", "elements-draft.csv"],
                [("문단·도면 대응 형식", "pass"), ("원본 시각 확인", "unverified")])
    r = read_json(b / "result.json")
    r["input_snapshot"] = "SNAP-T-UND-001-A1"
    write_json(b / "result.json", r)
    L.run("run_adapter", ["event", ws, "--event-id", "EV-0001", "--type", "done", "--task", "T-UND-001", "--attempt", "attempt-001"])
    L.run("result_check", [ws, "tasks/T-UND-001.json"])
    L.run("new_task", [ws, "understand-check", "--depends", "T-UND-001"], "→ 대조 워커는 다른 모델 계열(CHECKER_B)이 자동 배정됩니다.")
    L.h("0-4 사람: 초안 반영과 BASIS_APPROVAL → S2 의뢰 가능")
    L.run("apply_draft", [ws, "work/T-UND-001/attempt-001/elements-draft.csv", "case/elements.csv", "--actor", "HUMAN-01"],
          "→ 사람이 분해 초안을 확인한 뒤 사건 데이터에 반영(변경 전 파일은 audit/backup/).")
    L.run("new_task", [ws, "questions"])
    L.run("contract_check", [ws, "tasks/T-QST-001.json", "--roles", ws / "config/roles.json"], "→ 기준 승인 전이라 시작하지 않음.")
    L.run("approval_check", ["record", ws, "--type", "BASIS_APPROVAL", "--decision", "approved", "--actor", "HUMAN-01",
                             "--artifact", "case/claims.csv", "--artifact", "case/elements.csv", "--snapshot", "SNAP-T-UND-001-A1"])
    L.run("contract_check", [ws, "tasks/T-QST-001.json", "--roles", ws / "config/roles.json"],
          "→ 작업지시서에는 승인 '종류'가 적혀 있고, 시작할 때 유효한 최신 승인을 찾습니다.")
    L.save(out / "0-setup-log.md")


def deid_section(tmp, out):
    L = Log("비식별화 점검 — 배포 전 관문", [(str(tmp), "<임시>"), (str(PKG), "<starter>")])
    L.h("키트(starter) 전체")
    L.run("deid_scan", [PKG], "→ '실제 날짜 모양' 주의는 문서 작성일 등 의도한 날짜인지 사람이 확인합니다.")
    leak = Path(tmp) / "leak-test"
    leak.mkdir()
    lines = ["심판 번호 2099" + "당99999 (일부러 넣은 줄)",                # 조각내 적어 이 파일 자체는 걸리지 않게 함
             "경로 C:" + "\\Users\\someone\\cases\\x.pdf",
             "담당 someone" + "@example.invalid"]
    (leak / "note.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    L.h("일부러 심은 식별정보 후보 — 값은 다시 적지 않음")
    L.run("deid_scan", [leak])
    L.save(out / "D-deid-log.md")


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="세 시나리오 시범")
    ap.add_argument("--out", default=str(PKG / "dist" / "sample"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        (tmp / "a").mkdir()
        (tmp / "b").mkdir()
        (tmp / "c").mkdir()
        (tmp / "d").mkdir()
        (tmp / "s").mkdir()
        (tmp / "e").mkdir()
        scenario_setup(tmp / "s", out)
        scenario_a(tmp / "a", out)
        scenario_b(tmp / "b", out, PKG / "config" / "orca-help-samples")
        scenario_c(tmp / "c", out)
        scenario_e(tmp / "e", out)
        deid_section(tmp / "d", out)
    sys.stdout.write("시범 기록: {}\n".format(", ".join(sorted(p.name for p in out.iterdir()))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
