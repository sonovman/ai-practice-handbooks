# -*- coding: utf-8 -*-
"""실행 어댑터 — 업무 계층은 명령 문자열이 아니라 아래 개념만 부른다.

  probe     설치본에서 쓸 수 있는 기능 확인      python tools/run_adapter.py probe <orca 안내 출력.txt> --out work/orca-caps.json
  plan      Orca 명령안 만들기(실행하지 않음)    python tools/run_adapter.py plan <작업장> <tasks/작업.json> --caps work/orca-caps.json
  dispatch  워커 시작 기록(수동 인계 카드 생성)  python tools/run_adapter.py dispatch <작업장> <tasks/작업.json> --mode two-cli|desktop-cards|single-agent-sequential|orca
  event     완료·실패·질문 수신(이벤트 ID로 한 번만) python tools/run_adapter.py event <작업장> --event-id E1 --type done --task T --attempt attempt-001
  state     실행 상태 보기                       python tools/run_adapter.py state <작업장>

원칙
- 이 도구는 Orca 명령을 직접 실행하지 않는다. probe가 안내 출력에서 찾은 명령만으로 명령안을 만들고,
  찾지 못한 기능은 '미확인'으로 거부한다(추측 실행 금지).
- 같은 중복 방지 키(사건+작업+스냅샷 해시+모듈 버전)의 활성 실행이 있으면 시작하지 않는다.
  끝났는지 알 수 없는 실행은 unknown — 사람이 확인(event --type reconciled)하기 전에는 재시도하지 않는다.
- 실행 완료는 업무 검증 완료가 아니다. done 다음은 result_check.py → 사람 검수 → 승인.
- 수동 모드는 자동 상태 수신이 없다고 기록한다. 같은 모델의 새 대화와 다른 모델 검토를 같은 수준으로 적지 않는다.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract_check  # noqa: E402
from common import FAIL, read_json, task_file, utf8, worst, write_json  # noqa: E402

TERMINAL = {"done", "failed", "cancelled", "reconciled"}
MODES = {
    "orca": ("Orca 워커", "자동 상태 수신(check)"),
    "two-cli": ("두 CLI 세션을 사람이 연결", "자동 상태 수신 없음 — 사람이 완료를 알림"),
    "desktop-cards": ("데스크톱 앱 독립 대화 + 인계 카드", "자동 상태 수신 없음 — 사람이 카드를 옮김"),
    "single-agent-sequential": ("한 에이전트 순차 작업 + 별도 사람 검토", "자동 상태 수신 없음 · 독립 검토 아님"),
}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── probe / plan ─────────────────────────────────────────────
def probe(help_text):
    t = help_text
    has = lambda s: re.search(r"(?<![\w-])" + re.escape(s) + r"(?![\w-])", t) is not None  # noqa: E731
    caps = {
        "create_run": has("run-create"),
        "register_task": has("task-create"),
        "dispatch_by_task": has("worker-start") and has("--task"),
        "dispatch_by_spec_file": has("worker-start") and has("--spec-file"),
        "receive_events": has("check"),
        "wait": has("--wait"),
        "send_followup": has("send"),
        "read_worker": has("worker-read"),
        "gate": has("gate-create") and has("gate-resolve"),
        "cancel": has("worker-stop"),
    }
    if caps["register_task"] and caps["dispatch_by_task"]:
        profile = "task-then-worker"
    elif caps["dispatch_by_spec_file"]:
        profile = "spec-file"
    else:
        profile = "unknown"
    return {"profile": profile, "capabilities": caps}


def q(s):
    return '"' + s.replace('"', "'") + '"'


def plan(ws, task_path, caps):
    t = read_json(task_file(ws, task_path))
    prof = caps.get("profile")
    c = caps.get("capabilities", {})
    agent = "<역할 설정의 cli>"
    roles_p = Path(ws) / "config" / "roles.json"
    if roles_p.is_file():
        agent = read_json(roles_p)["profiles"].get(t["assignment"]["agent_profile"], {}).get("cli", agent)
    spec = "tasks/{}.json 작업지시서를 읽고 {}/{}에만 쓴다".format(t["task_id"], "work/" + t["task_id"], t["attempt_id"])
    lines, notes = [], []
    if prof == "unknown":
        return None, ["설치본에서 작업 등록·워커 시작 명령을 확인하지 못함 — 명령을 추측하지 않고 수동 모드로 진행"]
    if c.get("create_run"):
        lines.append("orca orchestration run-create --objective " + q("{} {}".format(t["matter_id"], t["purpose"])))
    if prof == "task-then-worker":
        lines.append("orca orchestration task-create --spec " + q(spec) + " --task-title " + q(t["task_id"]))
        lines.append("orca orchestration worker-start --task <위에서 받은 taskId> --worktree current --agent " + agent)
    else:
        lines.append("orca orchestration worker-start --spec-file tasks/{}.json --task-title {} --worktree current --agent {}".format(
            t["task_id"], q(t["task_id"]), agent))
        notes.append("spec-file 형식은 2026-12-10 공식 문서에 없음 — 설치본 안내로 다시 확인")
    if c.get("receive_events"):
        lines.append("orca orchestration check --run <runId>" + (" --wait" if c.get("wait") else ""))
    else:
        notes.append("이벤트 수신 명령 미확인 — 사람이 완료를 확인")
    if c.get("gate"):
        lines.append("orca orchestration gate-create --task <taskId> --question " + q("검수 후 다음 단계 진행?") + " --options '[\"진행\",\"보완\",\"중단\"]'")
        notes.append("관문 결과는 approvals/ 기록과 대조(approval_check.py --orca-gates). 사건 승인 기록이 기준")
    notes.append("이 명령안은 실행하지 않았음. 설치본의 `orca skills get orchestration --full`로 옵션을 확인한 뒤 사람이 실행")
    return lines, notes


# ── 이벤트 장부 ───────────────────────────────────────────────
def events(ws):
    p = Path(ws) / "audit" / "events.jsonl"
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def append(ws, ev):
    p = Path(ws) / "audit" / "events.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")


def state(ws):
    """키별 마지막 상태: running / unknown / done / failed / cancelled / reconciled."""
    st = {}
    for e in events(ws):
        k = e["key"]
        if e["type"] == "dispatched":
            st[k] = {"state": "running", "task": e["task_id"], "attempt": e["attempt_id"], "mode": e["mode"]}
        elif e["type"] == "connection_lost" and k in st and st[k]["state"] == "running":
            st[k]["state"] = "unknown"
        elif e["type"] in TERMINAL and k in st:
            st[k]["state"] = e["type"]
    return st


def dispatch(ws, task_path, mode, roles=None, at=None):
    res, key = contract_check.check(ws, task_path, roles)
    if worst(res) == FAIL:
        return False, "작업지시서 점검 실패 — 시작하지 않음", key
    t = read_json(task_file(ws, task_path))
    cur = state(ws).get(key)
    if cur and cur["state"] == "running":
        return False, "같은 키의 실행이 진행 중({} {}) — 새 워커를 시작하지 않음".format(cur["task"], cur["attempt"]), key
    if cur and cur["state"] == "unknown":
        return False, "이전 실행이 시작됐는지 확정할 수 없음(unknown) — 사람이 확인해 event --type reconciled 기록 후 재시도", key
    if cur and cur["state"] == "done" and t.get("retry_of") != cur["attempt"]:
        return False, "같은 입력으로 이미 완료됨 — 결과를 검수하거나, 미채택 뒤 재시도면 새 attempt_id와 retry_of={}로".format(cur["attempt"]), key
    if cur and cur["state"] in ("failed", "cancelled", "reconciled") and t.get("retry_of") != cur["attempt"]:
        return False, "재시도는 새 attempt_id와 retry_of={}로".format(cur["attempt"]), key
    label, recv = MODES[mode]
    card = Path(ws) / "tasks" / "cards" / "{}-{}.md".format(t["task_id"], t["attempt_id"])
    card.parent.mkdir(parents=True, exist_ok=True)
    card.write_text("\n".join([
        "[인계 카드 — {}]".format("합성 예시" if read_json(Path(ws) / "case" / "matter.json").get("synthetic") else "사건"),
        "",
        "사건: " + t["matter_id"],
        "작업: {} / {}".format(t["task_id"], t["attempt_id"]),
        "모듈: {} ({})".format(t["module"], t.get("profile", "none")),
        "쟁점: " + (", ".join(t["issue_ids"]) or "-"),
        "입력 기준: " + t["input_snapshot"],
        "역할: {} · 프로필 {}".format(t["assignment"]["role"], t["assignment"]["agent_profile"]),
        "실행 방식: {} — {}".format(label, recv),
        "",
        "읽을 것: " + ", ".join(t["read_scope"]),
        "쓸 곳(여기만): " + ", ".join(t["write_scope"]),
        "필수 산출물: " + ", ".join(t["required_outputs"]),
        "외부 검색: " + ("허용(승인된 공개 묶음만)" if t["external_search"] else "금지"),
        "",
        "지킬 것: 원본·공통 데이터·승인 파일을 고치지 않는다. 수정 제안은 proposals.json으로.",
        "주장마다 근거·불리한 자료·미확인 사항을 함께. 해시·검사 결과는 실제로 계산한 값만.",
        "",
        "다 되면: result.json(status 포함)을 쓰고, 사람(코디네이터)에게 완료를 알린다.",
        "돌아갈 곳: " + t["return_to"],
        "중복 방지 키: " + key,
    ]) + "\n", encoding="utf-8")
    append(ws, {"event_id": "dispatch-{}-{}".format(t["task_id"], t["attempt_id"]), "type": "dispatched",
                "key": key, "task_id": t["task_id"], "attempt_id": t["attempt_id"], "mode": mode,
                "receive": recv, "at": at or now()})
    return True, "시작 기록 + 인계 카드 {}".format(card.relative_to(ws).as_posix()), key


def event(ws, event_id, typ, task, attempt, note="", at=None):
    if any(e["event_id"] == event_id for e in events(ws)):
        return False, "이미 반영한 이벤트({}) — 무시".format(event_id)
    key = None
    for e in events(ws):
        if e["type"] == "dispatched" and e["task_id"] == task and e["attempt_id"] == attempt:
            key = e["key"]
    if key is None:
        return False, "시작 기록이 없는 작업의 이벤트 — 반영하지 않고 사람 확인"
    append(ws, {"event_id": event_id, "type": typ, "key": key, "task_id": task, "attempt_id": attempt,
                "note": note, "at": at or now()})
    nxt = {"done": "실행 완료 ≠ 검증 완료 → result_check.py로 결과물 점검",
           "failed": "원인 확인 후 새 attempt로 재시도", "connection_lost": "상태 unknown — 재시도 전에 사람 확인",
           "question": "범위 안의 보완 지시(send_followup) 또는 사람 결정 요청"}.get(typ, "")
    return True, "반영: {} {} {} {}".format(typ, task, attempt, ("— " + nxt) if nxt else "")


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="실행 어댑터")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe")
    p.add_argument("help_text")
    p.add_argument("--out")
    pl = sub.add_parser("plan")
    pl.add_argument("workspace")
    pl.add_argument("task")
    pl.add_argument("--caps", required=True)
    d = sub.add_parser("dispatch")
    d.add_argument("workspace")
    d.add_argument("task")
    d.add_argument("--mode", required=True, choices=list(MODES))
    d.add_argument("--roles")
    e = sub.add_parser("event")
    e.add_argument("workspace")
    e.add_argument("--event-id", required=True)
    e.add_argument("--type", required=True, choices=["done", "failed", "cancelled", "question", "connection_lost", "reconciled"])
    e.add_argument("--task", required=True)
    e.add_argument("--attempt", required=True)
    e.add_argument("--note", default="")
    s = sub.add_parser("state")
    s.add_argument("workspace")
    a = ap.parse_args(argv)
    if a.cmd == "probe":
        caps = probe(Path(a.help_text).read_text(encoding="utf-8"))
        if a.out:
            write_json(a.out, caps)
        sys.stdout.write("실행 프로필: {}\n".format(caps["profile"]))
        for k, v in caps["capabilities"].items():
            sys.stdout.write("  {:22} {}\n".format(k, "확인" if v else "미확인"))
        return 0 if caps["profile"] != "unknown" else 1
    if a.cmd == "plan":
        lines, notes = plan(a.workspace, a.task, read_json(a.caps))
        if lines is None:
            sys.stdout.write("명령안 없음: " + notes[0] + "\n")
            return 1
        sys.stdout.write("# Orca 명령안 (실행하지 않음)\n" + "\n".join(lines) + "\n\n" + "\n".join("- " + n for n in notes) + "\n")
        return 0
    if a.cmd == "dispatch":
        ok, msg, key = dispatch(a.workspace, a.task, a.mode, a.roles)
        sys.stdout.write(("시작: " if ok else "보류: ") + msg + "\n중복 방지 키: {}\n".format(key))
        return 0 if ok else 1
    if a.cmd == "event":
        ok, msg = event(a.workspace, a.event_id, a.type, a.task, a.attempt, a.note)
        sys.stdout.write(msg + "\n")
        return 0 if ok else 1
    for k, v in state(a.workspace).items():
        sys.stdout.write("{}  {:10} {} {} ({})\n".format(k, v["state"], v["task"], v["attempt"], v["mode"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
