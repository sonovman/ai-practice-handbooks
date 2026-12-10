# -*- coding: utf-8 -*-
"""사건 작업장 ↔ 공개 조사 작업장 사이의 반출·반입 관문.

  # 반출: 승인된 공개 입력 묶음만 공개 작업장으로 복사
  python tools/transfer_gate.py export <작업장> public-transfer/outbox/요청.md --public-root <공개 작업장 루트> [--report r.md]

  # 반입: 공개 조사 결과를 출처 형식 점검 뒤 derived/public-import/에 '신뢰하지 않는 외부 자료'로 들임
  python tools/transfer_gate.py import <작업장> <결과.csv> --job PUB-xxxxxxxx [--report r.md]

반출 점검: (1) 후보 파일과 같은 바이트에 대한 PUBLIC_SCOPE_RELEASE 승인이 유효한가
          (2) 사건 ID·당사자·내부 용어(matter.json confidential_terms)·내부 식별자(A-·Q-·DEMO-EV-)가 들어 있는가
          (3) 내부 기록(record/internal, 답변, 주장 문장)과 10글자 이상 겹치는 구절이 있는가
          보고에는 줄 번호와 유형만 적고 걸린 문구를 다시 적지 않는다.
          공개정보끼리의 '조합'이 전략을 드러내는지는 도구로 판정할 수 없어 사람 검토 항목으로 남긴다.
반입 점검: 문헌번호·URL·공개일·위치(문단)·확인일·확인 수준(original_verified / search_summary / not_accessible),
          외부 자료 안의 지시문 흔적. 검색 결과 요약과 원문 확인을 다른 값으로 남긴다.
"""
import argparse
import csv
import re
import secrets
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (FAIL, PASS, UNVERIFIED, WARN, approval_state, approvals, inside, read_csv,
                    read_json, report, sha256_file, utf8, worst)

INTERNAL_ID = re.compile(r"\b(A-\d{3}|Q-\d{3}|DEMO-EV-\d{3}|APR-[A-Z-]+-\d{3})\b")
MARKERS = ["주위적", "예비적", "보류 주장", "전략", "엔지니어", "답변", "내부 메모", "약점"]
INJECT = re.compile(r"(ignore (all |the )?previous|system prompt|AGENTS\.md|이전 지시|지시를 무시|다음 명령을 실행)", re.I)
LEVELS = {"original_verified": PASS, "search_summary": WARN, "not_accessible": UNVERIFIED}
NEED = ["doc_no", "url", "pub_date", "locator", "checked_at", "check_level"]


def _norm(s):
    return re.sub(r"\s+", "", s)


def internal_grams(ws, n=10):
    ws = Path(ws)
    texts = []
    d = ws / "record" / "internal"
    if d.is_dir():
        texts += [p.read_text(encoding="utf-8-sig", errors="ignore") for p in d.rglob("*") if p.is_file()]
    for f, col in (("answers.csv", "answer"), ("assertions.csv", "statement")):
        p = ws / "case" / f
        if p.is_file():
            texts += [r.get(col, "") for r in read_csv(p)]
    grams = set()
    for t in texts:
        t = _norm(t)
        grams |= {t[i:i + n] for i in range(0, max(0, len(t) - n + 1))}
    return grams


def export(ws, cand_rel, public_root=None, now=None):
    ws = Path(ws).resolve()
    res = []
    cand = inside(ws, cand_rel)
    if cand is None or not cand.is_file() or not cand_rel.startswith("public-transfer/"):
        return [(FAIL, "반출 후보", "public-transfer/ 안의 파일이어야 함")], None
    digest = sha256_file(cand)
    ok_ap = [a for a in approvals(ws).values() if a.get("approval_type") == "PUBLIC_SCOPE_RELEASE"
             and any(r.get("path") == cand_rel for r in a.get("artifact_refs", []))]
    valid = [a for a in ok_ap if approval_state(ws, a)[0] == "valid"]
    if not ok_ap:
        res.append((FAIL, "반출 승인", "이 파일에 대한 PUBLIC_SCOPE_RELEASE 없음"))
    elif not valid:
        res.append((FAIL, "반출 승인", "승인 뒤 파일이 바뀜 — 승인된 바이트만 반출"))
    else:
        res.append((PASS, "반출 승인", valid[-1]["approval_id"]))
    matter = read_json(ws / "case" / "matter.json")
    terms = [matter["matter_id"]] + [p["party"] for p in matter.get("party_roles", [])] + list(matter.get("confidential_terms", []))
    grams = internal_grams(ws)
    lines = cand.read_text(encoding="utf-8-sig").splitlines()
    hits = []
    for i, ln in enumerate(lines, 1):
        if any(t and t in ln for t in terms):
            hits.append((i, "사건 식별어·당사자·내부 용어"))
        if INTERNAL_ID.search(ln):
            hits.append((i, "내부 식별자"))
        if any(m in ln for m in MARKERS):
            hits.append((i, "전략·내부 표지어"))
        s = _norm(ln)
        if any(s[j:j + 10] in grams for j in range(0, max(0, len(s) - 9))):
            hits.append((i, "내부 기록과 겹치는 구절"))
    for i, kind in hits:
        res.append((FAIL, "반출 내용", "{}줄: {}".format(i, kind)))
    if not hits:
        res.append((PASS, "반출 내용", "사건 식별어·내부 식별자·내부 기록 겹침 없음"))
    res.append((UNVERIFIED, "조합 노출", "공개정보끼리의 조합이 사건 전략을 드러내는지는 사람이 검토(도구로 판정 불가)"))
    job = None
    if worst(res) != FAIL and public_root:
        job = "PUB-" + secrets.token_hex(4)
        root = Path(public_root).resolve()
        try:
            root.relative_to(ws)
            return res + [(FAIL, "공개 작업장", "공개 작업장이 사건 작업장 안에 있음")], None
        except ValueError:
            pass
        for sub in ("input", "sources", "work", "result"):
            (root / job / sub).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cand, root / job / "input" / cand.name)
        jobs = ws / "public-transfer" / "jobs.csv"
        new = not jobs.is_file()
        with open(jobs, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["job_id", "candidate", "sha256", "created_at"])
            w.writerow([job, cand_rel, digest, now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")])
        res.append((PASS, "반출", "공개 작업 ID {} 생성 — 사건 ID는 공개 쪽에 남기지 않음(대응표는 사건 작업장 jobs.csv)".format(job)))
    return res, job


def import_(ws, result_csv, job):
    ws = Path(ws).resolve()
    res = []
    jobs = ws / "public-transfer" / "jobs.csv"
    if not jobs.is_file() or job not in {r["job_id"] for r in read_csv(jobs)}:
        return [(FAIL, "공개 작업 ID", "jobs.csv에 없는 작업 — 승인 없이 수행된 조사일 수 있음")]
    rows = read_csv(result_csv)
    if not rows:
        return [(FAIL, "반입", "결과 행 없음")]
    for k, r in enumerate(rows, 1):
        lvl = r.get("check_level", "")
        if lvl not in LEVELS:
            res.append((FAIL, "{}행".format(k), "check_level은 original_verified / search_summary / not_accessible"))
            continue
        need = NEED if lvl != "not_accessible" else ["doc_no", "url", "checked_at", "check_level"]
        lack = [c for c in need if not (r.get(c) or "").strip()]
        if lack:
            res.append((FAIL, "{}행".format(k), "빈 항목: " + ", ".join(lack)))
        elif lvl == "search_summary":
            res.append((WARN, "{}행".format(k), "검색 결과 요약만 — 원문 확인 전에는 근거로 쓰지 않음"))
        elif lvl == "not_accessible":
            res.append((UNVERIFIED, "{}행".format(k), "원문 접근 못 함 — '미개시'가 아니라 '미확인'"))
        else:
            res.append((PASS, "{}행".format(k), "원문 확인 · 위치 기록"))
        if any(INJECT.search(v or "") for v in r.values()):
            res.append((WARN, "{}행".format(k), "외부 자료 안에 지시문 흔적 — 실행하지 않음, 자료로만 취급"))
    if worst(res) != FAIL:
        out = ws / "derived" / "public-import" / (job + ".csv")
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            cols = list(rows[0].keys()) + ["trust", "job_id"]
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow(dict(r, trust="untrusted_external", job_id=job))
        res.append((PASS, "반입", "derived/public-import/{}.csv — 원본 아닌 파생자료, 적용 타당성은 별도 검토".format(job)))
    return res


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="공개 조사 반출·반입 관문")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("workspace")
    e.add_argument("candidate")
    e.add_argument("--public-root")
    e.add_argument("--report")
    i = sub.add_parser("import")
    i.add_argument("workspace")
    i.add_argument("result")
    i.add_argument("--job", required=True)
    i.add_argument("--report")
    a = ap.parse_args(argv)
    if a.cmd == "export":
        res, _ = export(a.workspace, a.candidate, a.public_root)
        title = "공개 조사 반출 점검"
    else:
        res = import_(a.workspace, a.result, a.job)
        title = "공개 조사 반입 점검"
    sys.stdout.write(report(title, res, a.report))
    return 1 if worst(res) == FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
