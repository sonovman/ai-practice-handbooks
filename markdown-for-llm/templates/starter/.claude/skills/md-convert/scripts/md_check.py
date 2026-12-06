"""변환된 .md가 AI에 넘길 만한지 눈 검사 전에 기계로 먼저 거른다.

  python tools/md_check.py out                       # 폴더 안 .md 모두
  python tools/md_check.py out --numbers numbers.csv # 원본과 대조할 숫자 목록도 뽑기

찾는 것
  [멈춤] 빈 결과·'## Page N'만 남은 결과 → 스캔 PDF 의심(OCR 필요)
  [확인] 제목(#) 없음 · 표 칸 수 어긋남 · 비어 있는 표 머리줄 · 그림(그림 속 숫자는 빠짐)
         · 깨진 글자(�) · 페이지 번호/머리글 반복
  [정보] 글자 수, 어림 토큰(한글·영문 섞인 문서 기준 대략값)
멈춤이 하나라도 있으면 종료 코드 1. 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from collections import Counter
from pathlib import Path

NUM_RE = re.compile(
    r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(%|만\s?원|억\s?원|원|건|쪽|면|도|일|월|년)?")
DATE_RE = re.compile(r"\d{4}\s*[.\-/년]\s*\d{1,2}\s*[.\-/월]\s*\d{1,2}")


def estimate_tokens(text: str) -> int:
    """어림값(±30%): 한글 1자 ≈ 0.8, 영문 4자 ≈ 1, 숫자·기호 1자 ≈ 0.7 토큰.
    o200k 토크나이저로 시범 문서를 잰 값에 맞춘 근사다. 정확한 값은 각 서비스의 토큰 계산기로."""
    hangul = sum(1 for ch in text if "가" <= ch <= "힣")
    latin = len(re.findall(r"[A-Za-z]", text))
    other = len(re.sub(r"\s", "", text)) - hangul - latin
    return math.ceil(hangul * 0.8 + latin / 4 + other * 0.7)


def table_blocks(lines: list[str]) -> list[list[str]]:
    blocks, cur = [], []
    for ln in lines:
        if ln.strip().startswith("|"):
            cur.append(ln.strip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return blocks


def cells(row: str) -> list[str]:
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|"):
        row = row[:-1]
    return [c.strip() for c in row.split("|")]


def check_text(name: str, text: str) -> dict:
    issues: list[tuple[str, str]] = []
    lines = text.splitlines()
    body = [ln for ln in lines if ln.strip() and not re.fullmatch(r"#+\s*Page\s+\d+\s*", ln.strip())]
    chars = len(re.sub(r"\s", "", text))
    if not text.strip():
        issues.append(("멈춤", "빈 결과 — 글자층이 없는 스캔 PDF이거나 변환 실패. OCR 경로를 쓰세요."))
    elif not body or chars < 40:
        issues.append(("멈춤", f"내용이 거의 없음({chars}자) — 스캔 PDF 의심. OCR 경로를 쓰세요."))
    if text.strip() and not any(re.match(r"#{1,6}\s", ln) for ln in lines):
        issues.append(("확인", "제목(#)이 하나도 없음 — PDF는 제목 기호가 빠지기 쉽다. 큰 제목 앞에 # 를 직접 붙이면 AI가 구조를 더 잘 읽는다."))
    for i, blk in enumerate(table_blocks(lines), 1):
        widths = [len(cells(r)) for r in blk]
        if len(set(widths)) > 1:
            issues.append(("확인", f"표 {i}: 줄마다 칸 수가 다름 {sorted(set(widths))} — 칸이 무너졌을 수 있다. 원본과 대조."))
        if blk and all(c == "" for c in cells(blk[0])):
            issues.append(("확인", f"표 {i}: 머리줄이 비어 있음 — 실제 머리글이 둘째 줄로 밀렸다. 첫 줄을 머리글로 고치면 좋다."))
    imgs = len(re.findall(r"!\[[^\]]*\]\(", text))
    if imgs:
        issues.append(("확인", f"그림 {imgs}개 — 그림·그래프 속 숫자는 글로 옮겨지지 않는다. 중요한 그림은 한 줄 설명을 직접 적거나 원본을 함께 보여 주라."))
    if "�" in text:
        issues.append(("확인", "깨진 글자(�)가 있음 — 인코딩·글꼴 문제. 원본과 대조."))
    rep = [ln for ln, n in Counter(ln.strip() for ln in lines if 3 <= len(ln.strip()) <= 60).items() if n >= 4]
    if rep:
        issues.append(("확인", f"같은 줄이 4번 이상 반복 {rep[:2]} — 머리글·바닥글·쪽 번호일 수 있다. 지우면 토큰이 준다."))
    return {"name": name, "chars": chars, "tokens": estimate_tokens(text), "issues": issues}


def extract_numbers(name: str, text: str) -> list[list[str]]:
    rows = []
    for n, ln in enumerate(text.splitlines(), 1):
        for m in DATE_RE.finditer(ln):
            rows.append([name, str(n), m.group(0), "날짜", ln.strip()[:80], ""])
        for m in NUM_RE.finditer(ln):
            val = m.group(0).strip()
            if not m.group(2) and "," not in val and "." not in val and len(val) < 3:
                continue  # 목록 번호·한 자리 숫자는 뺀다
            rows.append([name, str(n), val, "숫자", ln.strip()[:80], ""])
    return rows


def run(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="변환된 .md 점검")
    ap.add_argument("paths", nargs="+", help=".md 파일 또는 폴더")
    ap.add_argument("--numbers", help="원본 대조용 숫자 목록 CSV를 쓸 경로")
    a = ap.parse_args(argv)
    files: list[Path] = []
    for p in map(Path, a.paths):
        files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
    if not files:
        print("[알림] 점검할 .md가 없습니다.")
        return 0
    stop = 0
    nums: list[list[str]] = []
    print("| 파일 | 글자 | 어림 토큰 | 판정 |\n| --- | ---: | ---: | --- |")
    results = []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        r = check_text(f.name, text)
        results.append(r)
        levels = {lv for lv, _ in r["issues"]}
        verdict = "멈춤" if "멈춤" in levels else ("확인" if levels else "통과")
        stop += verdict == "멈춤"
        print(f"| {f.name} | {r['chars']:,} | {r['tokens']:,} | {verdict} |")
        if a.numbers:
            nums += extract_numbers(f.name, text)
    print()
    for r in results:
        for lv, msg in r["issues"]:
            print(f"- [{lv}] {r['name']}: {msg}")
    if a.numbers:
        with open(a.numbers, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["파일", "줄", "값", "종류", "문맥", "원본과 일치(O/X)"])
            w.writerows(nums)
        print(f"\n원본 대조용 숫자 {len(nums)}개 → {a.numbers} (마지막 칸을 사람이 채운다)")
    return 1 if stop else 0


if __name__ == "__main__":
    sys.exit(run())
