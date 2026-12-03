#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""common.py — 키트 도구 공용 함수 (표준 라이브러리만)"""
import csv
import io
import json
import os
import sys


def setup_stdout():
    """Windows 콘솔에서도 한글이 깨지지 않게."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def read_csv(path):
    """UTF-8(BOM 포함)·CP949 CSV/TSV를 읽어 dict 목록으로. 열 이름 앞뒤 공백 제거."""
    with open(path, "rb") as f:
        raw = f.read()
    text = None
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("인코딩을 알 수 없습니다: %s" % path)
    delim = "\t" if path.lower().endswith(".tsv") or ("\t" in text.splitlines()[0] if text else False) else ","
    rows = []
    for r in csv.DictReader(io.StringIO(text), delimiter=delim):
        rows.append({(k or "").strip(): (v or "").strip() for k, v in r.items()})
    return rows


def read_json(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def write_text(path, text):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def pick(row, *names, default=""):
    """여러 후보 열 이름 중 있는 값을 돌려준다(한/영 열 이름 모두 허용)."""
    for n in names:
        if n in row and row[n] != "":
            return row[n]
    return default


def to_prob(v):
    """'70', '70%', '0.7' → 0.7. 비거나 이상하면 None."""
    v = (v or "").strip().replace("%", "")
    if not v:
        return None
    try:
        x = float(v)
    except ValueError:
        return None
    if x > 1:
        x = x / 100.0
    if x < 0 or x > 1:
        return None
    return x


def to_outcome(v):
    """'맞음/틀림', 'O/X', '1/0', 'Y/N' → 1/0. 모르면 None."""
    v = (v or "").strip().lower()
    if v in ("맞음", "정답", "성공", "o", "1", "y", "yes", "true", "통과"):
        return 1
    if v in ("틀림", "오답", "실패", "x", "0", "n", "no", "false", "미통과"):
        return 0
    return None


def yes(v):
    return (v or "").strip().lower() in ("y", "yes", "예", "o", "1", "true", "완료")
