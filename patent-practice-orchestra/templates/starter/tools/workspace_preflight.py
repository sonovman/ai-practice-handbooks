# -*- coding: utf-8 -*-
"""사건 작업장 시작 점검.

  python tools/workspace_preflight.py <작업장> [--roles config/roles.json] [--report 결과.md]

보는 것
  1. WORKSPACE.json·case/matter.json 형식(schemas/matter.schema.json)
  2. 필수 폴더(case·record/originals·derived·snapshots·tasks·work·reviews·approvals·artifacts·public-transfer·releases·audit)
  3. Git 경계 — 작업장 자신뿐 아니라 상위 폴더의 저장소까지 찾는다.
     git_policy=none 이면 저장소 안에 있는 것 자체가 실패.
     git_policy=local-only 이면 원격이 있거나, .gitignore에 기록 제외 규칙이 '주석이 아닌 줄로' 없으면 실패.
  4. 심볼릭 링크 등으로 작업장 밖을 가리키는 경로
  5. 기한의 출처·이행 확인자
  6. 역할 설정이 허용 서비스 밖의 서비스를 쓰는지(--roles)
종료코드: 실패가 있으면 1.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (FAIL, PASS, UNVERIFIED, WARN, load_schema, read_csv, read_json, report, utf8,
                    validate, worst)

DIRS = ["case", "record/originals", "derived", "snapshots", "tasks", "work", "reviews", "approvals",
        "artifacts", "public-transfer", "releases", "audit"]
MUST_IGNORE = ["record/", "work/", "derived/", "public-transfer/", "audit/", "case/answers.csv"]


def find_git_root(start):
    p = Path(start).resolve()
    for q in [p] + list(p.parents):
        if (q / ".git").exists():
            return q
    return None


def active_ignore_lines(*files):
    lines = set()
    for f in files:
        if f.is_file():
            for ln in f.read_text(encoding="utf-8-sig").splitlines():
                s = ln.strip()
                if s and not s.startswith("#"):
                    lines.add(s.lstrip("/"))
    return lines


def git_remotes(repo):
    try:
        r = subprocess.run(["git", "-C", str(repo), "remote"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return [x for x in r.stdout.split() if x] if r.returncode == 0 else None


def check(ws, roles_path=None):
    ws = Path(ws).resolve()
    res = []
    # 1 형식
    marker = ws / "WORKSPACE.json"
    if not marker.is_file():
        res.append((FAIL, "작업장 표지", "WORKSPACE.json 없음 — 사건 작업장으로 만든 폴더가 아님"))
    else:
        m = read_json(marker)
        if m.get("kind") != "case-workspace":
            res.append((FAIL, "작업장 표지", "kind가 case-workspace가 아님"))
        else:
            res.append((PASS, "작업장 표지", "사건 작업장"))
    mp = ws / "case" / "matter.json"
    matter = {}
    if not mp.is_file():
        res.append((FAIL, "matter.json", "없음"))
    else:
        matter = read_json(mp)
        errs = validate(matter, load_schema("matter.schema.json"))
        res.append((FAIL, "matter.json", "; ".join(errs)) if errs else (PASS, "matter.json", "스키마 통과"))
        if "<채우기" in mp.read_text(encoding="utf-8-sig"):
            res.append((WARN, "matter.json", "아직 채우지 않은 칸(<채우기…>)이 있음 — 프롬프트 02로 채우기"))
    policy = matter.get("policy_profile", {})
    # 2 폴더
    missing = [d for d in DIRS if not (ws / d).is_dir()]
    res.append((FAIL, "필수 폴더", "없음: " + ", ".join(missing)) if missing else (PASS, "필수 폴더", "{}개 모두 있음".format(len(DIRS))))
    # 3 Git 경계
    repo = find_git_root(ws)
    gp = policy.get("git_policy", "none")
    if repo is None:
        res.append((PASS, "Git 경계", "작업장과 상위 폴더 어디에도 저장소 없음"))
    else:
        where = "작업장 자신" if repo == ws else "상위 폴더(작업장 밖)"
        if gp == "none":
            res.append((FAIL, "Git 경계", "{}의 Git 저장소 안에 있음 — git_policy=none. 저장소 밖 독립 폴더로 옮기세요".format(where)))
        elif repo != ws:
            res.append((FAIL, "Git 경계", "상위 저장소에 편입됨 — 템플릿 저장소의 배포 정책이 사건자료에 적용될 수 있음"))
        else:
            rem = git_remotes(repo)
            if rem is None:
                res.append((UNVERIFIED, "Git 원격", "git 명령을 실행하지 못해 원격을 확인하지 못함"))
            elif rem:
                res.append((FAIL, "Git 원격", "원격 {}개 — 사건 작업장은 원격 금지".format(len(rem))))
            else:
                res.append((PASS, "Git 원격", "원격 없음"))
            act = active_ignore_lines(ws / ".gitignore")
            lack = [x for x in MUST_IGNORE if x not in act and x.rstrip("/") not in act]
            res.append((FAIL, ".gitignore", "주석이 아닌 제외 규칙 없음: " + ", ".join(lack)) if lack
                       else (PASS, ".gitignore", "기록 제외 규칙이 활성 상태"))
    # 4 경로 탈출
    bad = []
    for dirpath, dirnames, filenames in os.walk(ws, followlinks=False):
        for n in dirnames + filenames:
            p = Path(dirpath) / n
            if p.is_symlink():
                try:
                    p.resolve().relative_to(ws)
                except ValueError:
                    bad.append(str(p.relative_to(ws)))
        dirnames[:] = [d for d in dirnames if d != ".git"]
    res.append((FAIL, "경로 탈출", "작업장 밖을 가리키는 링크: " + ", ".join(bad)) if bad else (PASS, "경로 탈출", "작업장 밖을 가리키는 링크 없음"))
    # 5 기한
    dp = ws / "case" / "deadlines.csv"
    if dp.is_file():
        rows = read_csv(dp)
        nosrc = [r["deadline_id"] for r in rows if not r.get("source_ref")]
        noconf = [r["deadline_id"] for r in rows if r.get("completion_status") == "done" and not r.get("confirmed_by")]
        if nosrc:
            res.append((WARN, "기한 출처", "출처 없는 기한: " + ", ".join(nosrc)))
        if noconf:
            res.append((WARN, "기한 이행", "확인자 없이 완료 처리: " + ", ".join(noconf)))
        if not rows:
            res.append((WARN, "기한", "기한이 하나도 없음 — 접수(prompts/02)에서 출처와 함께 채우기"))
        elif not nosrc and not noconf:
            res.append((PASS, "기한", "{}건 출처·확인자 있음".format(len(rows))))
    else:
        res.append((UNVERIFIED, "기한", "case/deadlines.csv 없음"))
    # 6 역할·서비스
    if roles_path:
        roles = read_json(roles_path)
        allowed = set(policy.get("allowed_services", []))
        public = set(policy.get("public_services", []))
        profiles = roles.get("profiles", {})
        bad = []
        for role, names in roles.get("roles", {}).items():
            for n in names:
                svc = profiles.get(n, {}).get("service", "?")
                if svc == "none":
                    continue
                ok = svc in public if role == "public_researcher" else svc in allowed
                if not ok:
                    bad.append("{}→{}({})".format(role, n, svc))
        res.append((FAIL, "허용 서비스", "사건 정책과 맞지 않는 배정: " + ", ".join(bad)) if bad
                   else (PASS, "허용 서비스", "사건 자료 역할은 내부 허용 서비스, 공개 조사 역할은 공개 전용 서비스만"))
    else:
        res.append((UNVERIFIED, "허용 서비스", "--roles 없이 실행 — 모델·계정 배정을 확인하지 않음"))
    return res


def main(argv=None):
    utf8()
    ap = argparse.ArgumentParser(description="사건 작업장 시작 점검")
    ap.add_argument("workspace")
    ap.add_argument("--roles")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    res = check(a.workspace, a.roles)
    sys.stdout.write(report("작업장 시작 점검", res, a.report))
    return 1 if worst(res) == FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
