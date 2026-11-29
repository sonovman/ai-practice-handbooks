#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stop_check.py — Claude Code 'Stop' 훅: 끝내기 전에 시험을 돌리고, 실패하면 종료 코드 2로 계속 고치게 한다.

동작
  1) Claude Code가 표준입력으로 주는 JSON(session_id, stop_hook_active 등)을 읽는다.
  2) 시험 명령을 실행한다. 명령은 인자로 주거나, .claude/hooks/test-command.txt 첫 줄에 적는다.
     (둘 다 없으면 아무것도 하지 않고 통과)
  3) 실패하면 마지막 출력 30줄을 표준오류로 보내고 종료 코드 2 → Claude는 멈추지 않고 고친다.
  4) 무한 반복을 막기 위해 같은 세션에서 연속 실패가 --max(기본 3)회에 이르면 통과시키고
     work/hook-log.txt에 "사람 확인 필요"를 남긴다. 시험이 통과하면 횟수를 0으로 돌린다.

settings.json 예 (.claude/settings.json):
  "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "python",
      "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/stop_check.py"]}]}]}
"""
import argparse
import datetime as _dt
import json
import os
import shlex
import subprocess
import sys


def project_dir():
    return os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def read_command(args_cmd):
    if args_cmd:
        return args_cmd
    p = os.path.join(project_dir(), ".claude", "hooks", "test-command.txt")
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8-sig") as f:
            for ln in f:
                ln = ln.strip()
                if ln and not ln.startswith("#"):
                    return ln
    return None


def state_path(session):
    d = os.path.join(project_dir(), "work")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f".stop-attempts-{session or 'none'}.json")


def load_count(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(json.load(f).get("fails", 0))
    except (OSError, ValueError):
        return 0


def save_count(path, n):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fails": n}, f)


def log(msg):
    d = os.path.join(project_dir(), "work")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "hook-log.txt"), "a", encoding="utf-8") as f:
        f.write(f"{_dt.datetime.now().isoformat(timespec='seconds')} {msg}\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("command", nargs="*", help="시험 명령 (없으면 test-command.txt)")
    ap.add_argument("--max", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args(argv)

    raw = sys.stdin.read() if not sys.stdin.isatty() else ""
    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        data = {}
    session = str(data.get("session_id", "none"))[:40]

    cmd = read_command(" ".join(a.command) if a.command else None)
    if not cmd:
        return 0
    spath = state_path(session)
    # 사용자의 새 지시로 시작된 턴이면(stop_hook_active가 아님) 횟수를 새로 센다
    fails = load_count(spath) if data.get("stop_hook_active") else 0
    if data.get("stop_hook_active") and fails >= a.max:
        log(f"[중단] 시험이 연속 {fails}회 실패 — 사람 확인 필요: {cmd}")
        save_count(spath, 0)
        return 0

    try:
        res = subprocess.run(shlex.split(cmd, posix=(os.name != "nt")), cwd=project_dir(),
                             capture_output=True, text=True, timeout=a.timeout,
                             encoding="utf-8", errors="replace")
        ok = res.returncode == 0
        out = (res.stdout or "") + (res.stderr or "")
    except FileNotFoundError as e:
        ok, out = False, f"명령을 찾을 수 없음: {e}"
    except subprocess.TimeoutExpired:
        ok, out = False, f"시험이 {a.timeout}초 안에 끝나지 않음"

    if ok:
        if fails:
            log(f"[통과] {fails}회 실패 뒤 시험 통과: {cmd}")
        save_count(spath, 0)
        return 0

    fails += 1
    save_count(spath, fails)
    tail = "\n".join(out.strip().splitlines()[-30:])
    log(f"[실패 {fails}/{a.max}] {cmd}")
    sys.stderr.write(
        f"끝내기 전 시험이 실패했습니다({fails}/{a.max}회). 아래 출력을 보고 원인을 고친 뒤 다시 끝내세요.\n"
        f"명령: {cmd}\n---\n{tail}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
