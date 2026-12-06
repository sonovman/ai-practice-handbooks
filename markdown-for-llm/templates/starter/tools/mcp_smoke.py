"""MCP 서버(STDIO)가 제대로 뜨는지 Claude Code에 붙이기 전에 직접 확인한다.

  python tools/mcp_smoke.py -- markitdown-mcp
  python tools/mcp_smoke.py --file "D:\\연습\\원본\\report.pdf" -- uvx markitdown-mcp

하는 일: initialize → tools/list → (--file 이 있으면) tools/call convert_to_markdown(file: URI)
결과: 서버 이름·도구 목록·변환 결과 앞부분. 실패하면 종료 코드 1. 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import json
import queue
import shutil
import subprocess
import sys
import threading
from pathlib import Path

PROTOCOL = "2025-06-18"


class Client:
    def __init__(self, cmd: list[str]):
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                  errors="replace", bufsize=1)
        self.q: queue.Queue = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=lambda: [None for _ in self.p.stderr], daemon=True).start()
        self.n = 0

    def _read(self):
        for line in self.p.stdout:
            line = line.strip()
            if line.startswith("{"):
                try:
                    self.q.put(json.loads(line))
                except json.JSONDecodeError:
                    pass

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.p.stdin.flush()

    def call(self, method, params=None, timeout=60):
        self.n += 1
        mid = self.n
        self.send({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})
        while True:
            msg = self.q.get(timeout=timeout)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()
            self.p.wait()
        for s in (self.p.stdout, self.p.stderr):
            try:
                s.close()
            except Exception:
                pass


def run(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--" not in argv:
        print("사용법: python tools/mcp_smoke.py [--file 경로] -- <서버 명령>")
        return 2
    i = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--show", type=int, default=300, help="결과 앞부분 글자 수")
    a = ap.parse_args(argv[:i])
    cmd = argv[i + 1:]
    if cmd and Path(cmd[0]).exists():
        cmd[0] = str(Path(cmd[0]).resolve())
    elif cmd and shutil.which(cmd[0]):
        cmd[0] = shutil.which(cmd[0])
    try:
        c = Client(cmd)
    except FileNotFoundError:
        print(f"[실패] 서버 명령을 찾지 못했습니다: {cmd[0]}")
        return 1
    try:
        init = c.call("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                     "clientInfo": {"name": "mcp-smoke", "version": "1.0"}},
                      timeout=a.timeout)
        c.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        info = init.get("serverInfo", {})
        print(f"[1] 서버: {info.get('name')} {info.get('version', '')} (프로토콜 {init.get('protocolVersion')})")
        tools = c.call("tools/list", timeout=a.timeout).get("tools", [])
        print(f"[2] 도구: {', '.join(t['name'] for t in tools) or '(없음)'}")
        if a.file:
            uri = Path(a.file).resolve().as_uri()
            name = "convert_to_markdown" if any(t["name"] == "convert_to_markdown" for t in tools) else tools[0]["name"]
            res = c.call("tools/call", {"name": name, "arguments": {"uri": uri}}, timeout=a.timeout)
            text = "".join(x.get("text", "") for x in res.get("content", []) if x.get("type") == "text")
            print(f"[3] {name}({uri}) → {len(text)}자{' (오류 응답)' if res.get('isError') else ''}")
            print(text[: a.show])
            if res.get("isError") or not text.strip():
                return 1
        return 0
    except queue.Empty:
        print("[실패] 응답이 없습니다(시간 초과). 명령이 STDIO 서버인지, 설치가 끝났는지 확인하세요.")
        return 1
    except RuntimeError as e:
        print(f"[실패] {e}")
        return 1
    finally:
        c.close()


if __name__ == "__main__":
    sys.exit(run())
