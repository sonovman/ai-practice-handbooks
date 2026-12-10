# -*- coding: utf-8 -*-
"""작업지시서 점검 — 워커를 시작하기 전에.

  python tools/contract_check.py <작업장> <tasks/작업.json> [--roles config/roles.json] [--report 결과.md]

보는 것
  1. schemas/task.schema.json 형식, 사건 ID 일치, 쟁점 ID가 issues.csv에 있는지
  2. 입력 스냅샷: snapshots/<ID>/manifest.json에 적힌 파일의 해시가 지금도 같은지(다르면 '입력 변경됨')
  3. 선행 승인: approvals/에 있고, 승인 당시 파일과 지금 파일이 같은지, 모듈에 맞는 승인 종류인지
  4. 읽기·쓰기 범위: 작업장 안인지, 쓰기는 work/<task_id>/<attempt_id> 한 곳뿐인지,
     원본·승인·공통 데이터에 쓰려 하지 않는지, 다른 작업과 쓰기 경로가 겹치지 않는지
  5. 외부 검색: 조사 모듈 + public_only + PUBLIC_SCOPE_RELEASE + public-transfer 읽기일 때만 허용
  6. 독립성: 대조·공격 역할이 의존 작업의 작성 프로필과 같은 계열이면 주의(검증 수준을 낮춰 기록)
마지막에 중복 실행 방지 키(사건+작업+스냅샷 해시+모듈 버전)를 보여 준다.
종료코드: 실패가 있으면 1.
"""
import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deep_analysis  # noqa: E402
from common import (FAIL, PASS, UNVERIFIED, WARN, approval_state, inside, load_schema, resolve_approval,
                    read_csv, read_json, report, sha256_file, task_file, utf8, validate, worst)

NEEDS = {  # 모듈·프로필별로 반드시 앞서 있어야 할 승인 종류
    "tribunal-rebuttal": {"BASIS_APPROVAL"},
    "patent-orchestra": {"BASIS_APPROVAL"},
    "patent-matter-orchestra": set(),
}
PROTECTED = ("record/", "approvals/", "case/", "snapshots/", "releases/", "decisions/")
DEEP_PROFILES = ("claim-construction", "invention-essence")


def snapshot_hash(ws, snap):
    man = Path(ws) / "snapshots" / snap / "manifest.json"
    if not man.is_file():
        return None, ["스냅샷 manifest 없음: snapshots/{}/manifest.json".format(snap)]
    m = read_json(man)
    changed = []
    for f in m.get("files", []):
        p = inside(ws, f["path"])
        if p is None or not p.is_file():
            changed.append("없음 " + f["path"])
        elif sha256_file(p) != f["sha256"]:
            changed.append("바뀜 " + f["path"])
    h = hashlib.sha256(man.read_bytes()).hexdigest()
    return h, changed


def idem_key(matter, task, snap_hash, version):
    return hashlib.sha256("|".join([matter, task, snap_hash or "-", version or "-"]).encode()).hexdigest()[:16]


def check(ws, task_path, roles_path=None):
    ws = Path(ws).resolve()
    task_path = task_file(ws, task_path)
    t = read_json(task_path)
    res = []
    errs = validate(t, load_schema("task.schema.json"))
    if errs:
        return [(FAIL, "형식", e) for e in errs], None
    res.append((PASS, "형식", "task.schema.json 통과"))
    matter = read_json(ws / "case" / "matter.json")
    if t["matter_id"] != matter.get("matter_id"):
        res.append((FAIL, "사건 ID", "작업장 사건과 다름"))
    issues = {r["issue_id"] for r in read_csv(ws / "case" / "issues.csv")}
    unknown = [i for i in t["issue_ids"] if i not in issues]
    res.append((FAIL, "쟁점", "issues.csv에 없는 쟁점: " + ", ".join(unknown)) if unknown
               else (PASS, "쟁점", ", ".join(t["issue_ids"]) or "(쟁점 없음)"))
    # 스냅샷
    sh, changed = snapshot_hash(ws, t["input_snapshot"])
    if sh is None:
        res.append((FAIL, "입력 스냅샷", changed[0]))
    elif changed:
        res.append((FAIL, "입력 스냅샷", "입력 변경됨 — 새 스냅샷과 승인 재확인 필요: " + "; ".join(changed)))
    else:
        res.append((PASS, "입력 스냅샷", "기록된 해시와 같음"))
    # 승인
    have_types = set()
    for ref in t["requires_approvals"]:
        aid, a = resolve_approval(ws, ref)
        if not a:
            res.append((FAIL, "선행 승인", "{} 없음 — 사람 결정 전에는 시작하지 않음".format(ref)))
            continue
        st, why = approval_state(ws, a)
        if st == "valid":
            have_types.add(a.get("approval_type"))
            res.append((PASS, "선행 승인", "{} ({}) 유효".format(aid, a.get("approval_type"))))
        else:
            res.append((FAIL, "선행 승인", "{} {} — {}".format(aid, st, why)))
    # 정밀 분석: 사용자가 '필요하다'고 답한 기록이 있어야 시작
    dk = t.get("deep_analysis")
    if dk or t.get("profile") in DEEP_PROFILES:
        if not dk:
            res.append((FAIL, "정밀 분석 결정", "정밀 분석 프로필인데 deep_analysis(사용자 결정)가 없음"))
        else:
            dp_ = ws / "decisions" / (dk["decision_id"] + ".json")
            dec = read_json(dp_) if dp_.is_file() else None
            later = deep_analysis.latest(ws, dk["kind"], (t["issue_ids"] or [None])[0])
            if dec is None:
                res.append((FAIL, "정밀 분석 결정", "decisions/{}.json 없음 — 사용자에게 묻고 기록하기 전에는 시작하지 않음".format(dk["decision_id"])))
            elif dec.get("kind") != dk["kind"] or dec.get("answer") != "yes" or dk["kind"] != t.get("profile"):
                res.append((FAIL, "정밀 분석 결정", "{}는 이 작업의 '필요(yes)' 결정이 아님".format(dk["decision_id"])))
            elif later and later["decision_id"] != dec["decision_id"] and later.get("answer") == "no":
                res.append((FAIL, "정밀 분석 결정", "그 뒤 사용자가 필요 없다고 답함({}) — 시작하지 않음".format(later["decision_id"])))
            else:
                ch = deep_analysis.basis_changed(ws, dec)
                res.append((WARN, "정밀 분석 결정", "{} 뒤 입력이 바뀜({}) — 사용자에게 다시 물을지 판단".format(dec["decision_id"], ", ".join(ch)))
                           if ch else (PASS, "정밀 분석 결정", "{} 사용자 답: “{}”".format(dec["decision_id"], dec.get("answer_quote", ""))))
    lack = NEEDS.get(t["module"], set()) - have_types
    if lack:
        res.append((FAIL, "승인 종류", "{} 모듈에 필요한 승인 없음: {}".format(t["module"], ", ".join(sorted(lack)))))
    # 범위
    expect = "work/{}/{}".format(t["task_id"], t["attempt_id"])
    for r in t["read_scope"]:
        if inside(ws, r) is None:
            res.append((FAIL, "읽기 범위", "작업장 밖: " + r))
    ws_bad = [w for w in t["write_scope"] if w.rstrip("/") != expect]
    if ws_bad or inside(ws, expect) is None:
        res.append((FAIL, "쓰기 범위", "쓰기는 {} 한 곳만 — 받은 값: {}".format(expect, ", ".join(t["write_scope"]))))
    elif any(w.startswith(PROTECTED) for w in t["write_scope"]):
        res.append((FAIL, "쓰기 범위", "원본·승인·공통 데이터에 쓰기 금지"))
    else:
        res.append((PASS, "쓰기 범위", expect))
    if (ws / expect).exists() and any((ws / expect).iterdir()):
        res.append((FAIL, "재실행", "같은 attempt 폴더에 결과가 있음 — 덮어쓰지 말고 새 attempt_id 사용"))
    for other in sorted((ws / "tasks").glob("*.json")):
        if other.resolve() == task_path:
            continue
        try:
            o = read_json(other)
        except Exception:
            continue
        if o.get("task_id") != t["task_id"] and set(o.get("write_scope", [])) & set(t["write_scope"]):
            res.append((FAIL, "동시 수정", "다른 작업({})과 쓰기 경로가 겹침".format(o.get("task_id"))))
    # 외부 검색
    if t["external_search"]:
        ok = (t["module"] == "patent-orchestra" and t["network_policy"] == "public_only"
              and "PUBLIC_SCOPE_RELEASE" in have_types
              and all(r.startswith("public-transfer/") for r in t["read_scope"]))
        res.append((PASS, "외부 검색", "승인된 공개 묶음만 읽는 공개 조사") if ok else
                   (FAIL, "외부 검색", "조사 모듈·public_only·PUBLIC_SCOPE_RELEASE·public-transfer 읽기 조건을 모두 갖춰야 함"))
    elif t["network_policy"] == "public_only":
        res.append((WARN, "외부 검색", "public_only인데 external_search=false — 의도 확인"))
    else:
        res.append((PASS, "외부 검색", "외부 검색 없음({})".format(t["network_policy"])))
    # 역할·독립성
    if roles_path:
        roles = read_json(roles_path)
        role, prof = t["assignment"]["role"], t["assignment"]["agent_profile"]
        if prof not in roles.get("roles", {}).get(role, []):
            res.append((FAIL, "역할 배정", "{} 역할에 허용되지 않은 프로필 {}".format(role, prof)))
        if role in ("evidence_checker", "opposing_reviewer"):
            fam = roles["profiles"].get(prof, {}).get("family")
            for dep in t["depends_on"]:
                dp = ws / "tasks" / (dep + ".json")
                if dp.is_file():
                    dprof = read_json(dp)["assignment"]["agent_profile"]
                    dfam = roles["profiles"].get(dprof, {}).get("family")
                    if dprof == prof:
                        res.append((FAIL, "독립성", "작성 작업({})과 같은 프로필 — 자기 검토".format(dep)))
                    elif dfam == fam:
                        res.append((WARN, "독립성", "작성 작업({})과 같은 모델 계열 — review_mode=same_model_new_session으로 기록".format(dep)))
                    else:
                        res.append((PASS, "독립성", "작성 작업({})과 다른 계열 — cross_model".format(dep)))
    else:
        res.append((UNVERIFIED, "역할 배정", "--roles 없이 실행"))
    key = idem_key(t["matter_id"], t["task_id"], sh, t.get("module_version"))
    return res, key


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="작업지시서 점검")
    ap.add_argument("workspace")
    ap.add_argument("task")
    ap.add_argument("--roles")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    res, key = check(a.workspace, a.task, a.roles)
    sys.stdout.write(report("작업지시서 점검", res, a.report))
    if key:
        sys.stdout.write("중복 실행 방지 키: {}\n".format(key))
    return 1 if worst(res) == FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
