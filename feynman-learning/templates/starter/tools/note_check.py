#!/usr/bin/env python3
"""파인만 노트 점검기 — 빈칸, 막힌 곳과 출처 확인의 짝, 한 장 대본 분량을 봅니다 (핸드북 50).

  python tools/note_check.py work/토큰.md
  python tools/note_check.py work/토큰.md --terms notes/terms.txt --script-max 900 --report work/토큰-점검.md

노트 양식은 notes/feynman-note.md 입니다(## 1 ~ ## 8 제목).
  - 각 칸이 비었거나 ✏️ 표시가 남았으면 '빈칸'
  - '3. 막힌 곳' 항목 수보다 '4. 출처 확인' 항목이 적으면 '확인 안 된 빈틈'
  - '7. 한 장 대본'이 --script-max 글자(공백 제외, 기본 900 ≈ 말하기 2분 안팎)를 넘으면 '대본이 김'
  - '5. 다시 쓴 설명'은 jargon_check 로 함께 점검
종료코드: 문제가 없으면 0, 있으면 1. 표준 라이브러리만 씁니다.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jargon_check  # noqa: E402

SECTIONS = {
    1: "개념과 목표", 2: "백지 설명", 3: "막힌 곳", 4: "출처로 돌아가 확인한 것",
    5: "다시 쓴 설명", 6: "비유와 그 한계", 7: "한 장 대본", 8: "복습과 전달",
}
PLACEHOLDER = "✏️"


def split_sections(text):
    found = {}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^##\s*(\d+)\.", line)
        if m:
            cur = int(m.group(1))
            found[cur] = []
            continue
        if cur is not None:
            found[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in found.items()}


def bullets(body):
    items = []
    for line in body.splitlines():
        m = re.match(r"^\s*[-*]\s+(.*)$", line)
        if m and m.group(1).strip() and PLACEHOLDER not in m.group(1):
            items.append(m.group(1).strip())
    return items


def is_blank(body):
    if not body:
        return True
    if PLACEHOLDER in body:
        return True
    plain = re.sub(r"[-*>\s`:]", "", body)
    return len(plain) < 2


def check(text, terms=None, script_max=900):
    secs = split_sections(text)
    problems = []
    for n, name in SECTIONS.items():
        if n not in secs:
            problems.append("제목 없음: ## {}. {}".format(n, name))
        elif is_blank(secs[n]):
            problems.append("빈칸: {}. {}".format(n, name))
    gaps = bullets(secs.get(3, ""))
    checks = bullets(secs.get(4, ""))
    if gaps and len(checks) < len(gaps):
        problems.append("확인 안 된 빈틈: 막힌 곳 {}개 중 출처 확인 {}개".format(len(gaps), len(checks)))
    script = secs.get(7, "")
    slen = len(re.sub(r"\s", "", script))
    if script and PLACEHOLDER not in script and slen > script_max:
        problems.append("대본이 김: {}자 > {}자 — 한 장(1~2분) 안으로 줄이기".format(slen, script_max))
    jr = None
    body5 = secs.get(5, "")
    if body5 and not is_blank(body5):
        jr = jargon_check.check(body5, terms or [])
        if jr["verdict"] != "통과":
            problems.append("다시 쓴 설명 다듬기: 풀지 않은 용어 {}·긴 문장 {}·얼버무림 {}".format(
                len(jr["terms"]), len(jr["long"]), len(jr["vague"])))
    return {"problems": problems, "gaps": len(gaps), "checks": len(checks),
            "script_len": slen, "jargon": jr}


def to_markdown(r, name):
    out = ["# 노트 점검 — " + name, "",
           "- 판정: **{}**".format("완성" if not r["problems"] else "보완 필요"),
           "- 막힌 곳 {}개 · 출처 확인 {}개 · 한 장 대본 {}자".format(r["gaps"], r["checks"], r["script_len"]), ""]
    if r["problems"]:
        out += ["## 보완할 것", ""] + ["- " + p for p in r["problems"]] + [""]
    if r["jargon"] and r["jargon"]["verdict"] != "통과":
        out += [jargon_check.to_markdown(r["jargon"], "5. 다시 쓴 설명").replace("# 설명 점검", "## 설명 점검"), ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="파인만 노트 점검")
    ap.add_argument("file")
    ap.add_argument("--terms", help="전문용어 목록(한 줄에 하나)")
    ap.add_argument("--script-max", type=int, default=900)
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    text = jargon_check.read_text(a.file)
    r = check(text, jargon_check.load_terms(a.terms), a.script_max)
    md = to_markdown(r, Path(a.file).name)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(md + "\n", encoding="utf-8")
    sys.stdout.write(md + "\n")
    return 0 if not r["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
