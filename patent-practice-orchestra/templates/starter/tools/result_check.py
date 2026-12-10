# -*- coding: utf-8 -*-
"""모듈 결과물 점검 — 상위 계층이 채택 여부를 검토하기 전에.

  python tools/result_check.py <작업장> <tasks/작업.json> [--review reviews/공격.md --summary 요약.md] [--report 결과.md]

보는 것
  1. work/<task>/<attempt>/result.json 형식(schemas/result.schema.json)과 작업·시도·스냅샷 일치
  2. 상태별 필수 산출물: ready_for_review면 required_outputs 전부, partial·needs_input이면 빠진 것을 missing_inputs에 적었는지
  3. 산출물 해시를 다시 계산해 result.json 값과 대조(미리 채운 값·쓰기 범위 밖 경로 차단)
  4. 검사 결과 값(pass·warn·fail·unverified), fail이 있는데 ready_for_review로 올린 경우
  5. evidence-links.csv의 statement_type이 정해진 다섯 값인지, confirmed_fact에 원본 위치가 있는지
  6. --review·--summary: 반대편 검토의 OBJ-번호·U-번호가 요약(또는 result의 unresolved_items)에서 빠지지 않았는지
실행 성공 ≠ 업무 검증 완료. 통과해도 상태는 '상위 검수 대기'이며 자동 채택하지 않는다.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (FAIL, PASS, STATEMENT_TYPES, UNVERIFIED, WARN, inside, kit_tool, load_schema, read_csv,
                    read_json, report, sha256_file, task_file, utf8, validate, worst)

TAG = re.compile(r"\b(OBJ-\d{3}|U-\d{3})\b")


def check(ws, task_path, review=None, summary=None):
    ws = Path(ws).resolve()
    t = read_json(task_file(ws, task_path))
    base = "work/{}/{}".format(t["task_id"], t["attempt_id"])
    d = ws / base
    rp = d / "result.json"
    if not rp.is_file():
        return [(FAIL, "result.json", base + "/result.json 없음 — 워커가 결과 보고서를 쓰지 않음")], None
    r = read_json(rp)
    errs = validate(r, load_schema("result.schema.json"))
    if errs:
        return [(FAIL, "형식", e) for e in errs], r
    res = [(PASS, "형식", "result.schema.json 통과")]
    for k in ("task_id", "attempt_id", "input_snapshot"):
        if r[k] != t[k]:
            res.append((FAIL, "일치", "{}가 작업지시서와 다름".format(k)))
    st = r["status"]
    present = {Path(a["path"]).name for a in r["artifacts"]}
    lack = [o for o in t["required_outputs"] if o != "result.json" and not (d / o).is_file()]
    if st == "ready_for_review":
        res.append((FAIL, "필수 산출물", "없음: " + ", ".join(lack)) if lack else (PASS, "필수 산출물", "모두 있음"))
    elif st in ("partial", "needs_input"):
        if not r.get("missing_inputs"):
            res.append((FAIL, "부족 보고", "{}인데 missing_inputs가 비어 있음".format(st)))
        else:
            res.append((WARN, "부족 보고", "{} — 보완 요청 필요: {}".format(st, ", ".join(r["missing_inputs"]))))
    elif st == "needs_decision":
        res.append((WARN if r["requested_decisions"] else FAIL, "사람 결정",
                    "요청: " + ", ".join(r["requested_decisions"]) if r["requested_decisions"] else "결정 요청 목록 없음"))
    elif st in ("failed", "cancelled"):
        res.append((WARN, "상태", "{} — 결과는 미채택으로 보존".format(st)))
    # 해시
    for a in r["artifacts"]:
        rel = a["path"]
        if not rel.startswith(base + "/"):
            res.append((FAIL, "산출물 경로", "쓰기 범위 밖: " + rel))
            continue
        p = inside(ws, rel)
        if p is None or not p.is_file():
            res.append((FAIL, "산출물 해시", "파일 없음: " + rel))
        elif not re.fullmatch(r"[0-9a-f]{64}", a["sha256"]):
            res.append((FAIL, "산출물 해시", "해시 형식이 아님(미리 채운 값?): " + rel))
        elif sha256_file(p) != a["sha256"]:
            res.append((FAIL, "산출물 해시", "다시 계산한 값과 다름: " + rel))
        else:
            res.append((PASS, "산출물 해시", Path(rel).name))
    unlisted = [p.name for p in d.iterdir() if p.is_file() and p.name != "result.json" and p.name not in present]
    if unlisted:
        res.append((WARN, "산출물 목록", "result.json에 없는 파일: " + ", ".join(sorted(unlisted))))
    # 검사 결과
    fails = [c["check"] for c in r["checks"] if c["result"] == "fail"]
    unv = [c["check"] for c in r["checks"] if c["result"] == "unverified"]
    if fails and st == "ready_for_review":
        res.append((FAIL, "자체 검사", "fail이 있는데 ready_for_review: " + ", ".join(fails)))
    if unv:
        res.append((UNVERIFIED, "자체 검사", "미검증(통과로 보지 않음): " + ", ".join(unv)))
    if not r["checks"]:
        res.append((UNVERIFIED, "자체 검사", "검사 기록 없음"))
    # 근거 연결
    el = d / "evidence-links.csv"
    if el.is_file():
        bad, noloc = [], []
        for row in read_csv(el):
            if row.get("statement_type") not in STATEMENT_TYPES:
                bad.append(row.get("assertion_id", "?"))
            elif row["statement_type"] == "confirmed_fact" and not row.get("source_locator"):
                noloc.append(row.get("assertion_id", "?"))
        if bad:
            res.append((FAIL, "진술 성격", "정해진 다섯 값이 아님: " + ", ".join(bad)))
        if noloc:
            res.append((FAIL, "근거 위치", "확인된 사실인데 원본 위치 없음: " + ", ".join(noloc)))
        if not bad and not noloc:
            res.append((PASS, "근거 연결", "진술 성격·원본 위치 형식 통과"))
    # 정밀 분석: 31·32편 점검 도구를 다시 돌려 본다(워커가 '통과'라고 적은 것만 믿지 않음)
    prof = t.get("profile")
    if prof == "claim-construction" and (d / "construction.json").is_file():
        cc = kit_tool("construe_check")
        if cc is None:
            res.append((UNVERIFIED, "31편 해석 점검", "construe_check.py를 찾지 못함"))
        else:
            errs, warns = cc.check(read_json(d / "construction.json"))
            res.append((FAIL, "31편 해석 점검", "오류 {}건: ".format(len(errs)) + "; ".join(str(e) for e in errs[:3])) if errs
                       else (WARN if warns else PASS, "31편 해석 점검", "오류 0 · 경고 {}".format(len(warns))))
        if (d / "chart_construed.json").is_file():
            ch = read_json(d / "chart_construed.json")
            rv = [r["id"] for r in ch.get("rows", []) if r.get("needs_review")]
            if rv:
                res.append((WARN, "원장 반영", "재검토 표시 행: " + ", ".join(rv) + " — 사실 보강 또는 결론 재검토"))
    if prof == "invention-essence" and (d / "design_input.json").is_file():
        de = kit_tool("design_around_eval")
        if de is None:
            res.append((UNVERIFIED, "32편 평가", "design_around_eval.py를 찾지 못함"))
        else:
            doc = read_json(d / "design_input.json")
            chart = None
            for dep in t.get("depends_on", []):
                dt = read_json(ws / "tasks" / (dep + ".json"))
                cp = ws / "work" / dep / dt["attempt_id"] / "chart_construed.json"
                if cp.is_file():
                    chart = read_json(cp)
            results, errs = de.evaluate(doc, chart)
            if errs:
                res.append((FAIL, "32편 평가", "입력 오류 {}건: ".format(len(errs)) + "; ".join("{} {}".format(e[0], e[2]) for e in errs[:3])))
            elif not any(o.get("changes") for o in doc.get("options", [])):
                res.append((FAIL, "32편 평가", "변경(차이) 항목이 비어 있음 — 대상과 특허의 차이를 적지 않음"))
            else:
                s = "; ".join("{} 미국 {}·한국 {}".format(r["id"], r["result"]["us"]["overall"], r["result"]["kr"]["overall"]) for r in results)
                res.append((PASS, "32편 평가", "다시 계산: " + s + " (법적 결론 아님)"))
    # 반대 의견 보존
    if review and summary:
        rv = set(TAG.findall(task_file(ws, review).read_text(encoding="utf-8")))
        sm = set(TAG.findall(task_file(ws, summary).read_text(encoding="utf-8"))) | set(
            x for u in r["unresolved_items"] for x in TAG.findall(u))
        dropped = sorted(rv - sm)
        res.append((FAIL, "반대 의견 보존", "요약에서 빠진 반대 의견·미확인 사항: " + ", ".join(dropped)) if dropped
                   else (PASS, "반대 의견 보존", "검토의 {}개 항목이 모두 남아 있음".format(len(rv))))
    if worst(res) == FAIL:
        res.append((FAIL, "다음 처리", "채택하지 않음 — 수정·재시도(새 attempt) 또는 보완 요청"))
    elif st in ("partial", "needs_input"):
        res.append((WARN, "다음 처리", "부분 결과 보존 — 보완 요청 뒤 새 attempt"))
    elif st == "needs_decision":
        res.append((WARN, "다음 처리", "사람 결정 요청 — 결정 전 진행 안 함"))
    elif st in ("failed", "cancelled"):
        res.append((WARN, "다음 처리", "미채택 보존"))
    else:
        res.append((PASS, "다음 처리", "상위 검수 대기 — 자동 채택하지 않음"))
    return res, r


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="모듈 결과물 점검")
    ap.add_argument("workspace")
    ap.add_argument("task")
    ap.add_argument("--review")
    ap.add_argument("--summary")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    res, _ = check(a.workspace, a.task, a.review, a.summary)
    sys.stdout.write(report("결과물 점검", res, a.report))
    return 1 if worst(res) == FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
