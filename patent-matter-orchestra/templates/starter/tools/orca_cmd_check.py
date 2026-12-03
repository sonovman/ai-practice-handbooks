# -*- coding: utf-8 -*-
"""문서에 적은 orca 명령이 지금 설치된 Orca에 있는지 대조한다(명령을 실행하지 않는다).
사용: orca agent-context --json > work/orca-schema.json
      uv run --no-project python tools/orca_cmd_check.py work/orca-schema.json AGENTS.md prompts tasks .agents"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8


def load(p):
    raw = Path(p).read_bytes()
    t = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    return {c["command"]: set(c["flags"]) for c in json.loads(t)["commands"]}


def find(text):
    for m in re.finditer(r"(?:^|[`\s>])orca ([a-z][a-z-]*(?: [a-z][a-z-]*)*)([^\n`<]*(?:<[^\n`>]*>[^\n`<]*)*)", text):
        yield m.group(1), re.findall(r"(?<!\S)--([a-z-]+)", m.group(2)), text.count("\n", 0, m.start(1)) + 1


def check(text, schema):
    bad, n = [], 0
    for words, flags, ln in find(text):
        w = words.split()
        cmd = next((" ".join(w[:i]) for i in range(len(w), 0, -1) if " ".join(w[:i]) in schema), None)
        if cmd is None:
            if len(w) == 1 and not flags and any(k.startswith(w[0] + " ") for k in schema):
                n += 1  # 명령 묶음 이름만 적은 경우
                continue
            bad.append((ln, f"없는 명령: orca {words}"))
            continue
        n += 1
        bad += [(ln, f"orca {cmd}: 없는 옵션 --{f}") for f in flags if f not in schema[cmd]]
    return n, bad


def main():
    utf8()
    schema = load(sys.argv[1])
    total = fails = 0
    for a in sys.argv[2:]:
        p = Path(a)
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.suffix in (".md", ".html", ".txt"))):
            n, bad = check(f.read_text(encoding="utf-8"), schema)
            total += n
            fails += len(bad)
            for ln, msg in bad:
                print(f"[실패] {f.as_posix()}:{ln} {msg}")
    print(f"대조한 명령 {total}개 · 어긋남 {fails}개")
    return 1 if fails or not total else 0


if __name__ == "__main__":
    sys.exit(main())
