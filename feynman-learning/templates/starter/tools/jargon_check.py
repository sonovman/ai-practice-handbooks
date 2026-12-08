#!/usr/bin/env python3
"""내 설명 점검기 — 파인만 학습법의 '쉬운 말로 다시 쓰기'를 기계로 한 번 거릅니다 (핸드북 50).

  python tools/jargon_check.py work/내설명.md
  python tools/jargon_check.py work/내설명.md --terms notes/terms.txt --source inbox/교재발췌.txt
  python tools/jargon_check.py work/내설명.md --report work/점검.md --max-len 70

무엇을 보나
  1. 풀지 않은 용어   용어 목록(--terms)의 낱말·영문 약어·영문 낱말이 나왔는데
                       같은 문장에 '~란, 즉, 쉽게 말해, ~라고 부른다, (풀이)' 같은 풀이가 없고
                       바로 다음 문장도 '즉·다시 말해·예를 들어'로 시작하지 않는 경우
  2. 긴 문장          --max-len 글자(공백 제외, 기본 60)를 넘는 문장
  3. 얼버무림 말      '등, 뭔가, 아마, 일종의, 알아서, ~라고 한다' 같은 표현
  4. 교재 문장 복사    --source 원문과 공백을 뺀 15글자 이상이 그대로 겹치는 구간
                       (이름·문장을 외운 상태인지, 내 말로 바꾼 상태인지 가늠)

판정은 '통과' 또는 '다듬기'. 기계 점검은 보조 수단입니다. 설명이 맞는지는
출처로 돌아가 사람이 확인합니다. 표준 라이브러리만 씁니다(Python 3.9+).
"""
import argparse
import re
import sys
from pathlib import Path

VAGUE = ["등등", "뭔가", "아마도", "아마", "일종의", "알아서", "어떻게든", "그런 것",
         "같은 것", "것 같", "라고 한다", "라고 합니다", "라고 하더라", "다고 한다", "다고 합니다",
         "대충", "왠지"]
VAGUE_RE = [("등", re.compile(r"(?<=[가-힣A-Za-z0-9])\s등(?=[이을의은도과에으]|\s|$|[.,])"))]
EXPLAIN_MARKS = ["이란", "란 ", "라는 것은", "라는 건", "즉", "쉽게 말해", "다시 말해",
                 "말하자면", "뜻은", "뜻이다", "뜻입니다", "의미는", "비유하면", "예를 들어",
                 "라고 부른다", "라고 부릅니다", "이라 부른다", "라 부른다"]
NEXT_MARKS = ("즉", "다시 말해", "쉽게 말해", "말하자면", "예를 들어")
EN_STOP = {"AI", "OK", "PC", "TV", "vs", "e.g", "i.e"}
MIN_COPY = 15


def read_text(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def strip_markdown(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            continue  # 제목은 설명 문장이 아니므로 건너뜀
        if s.startswith(">"):
            s = s.lstrip("> ").strip()
        s = re.sub(r"^[-*+]\s+|^\d+[.)]\s+", "", s)
        lines.append(s)
    return "\n".join(lines)


def split_sentences(text):
    text = strip_markdown(text)
    parts = re.split(r"(?<=[.!?。])\s+|(?<=다\.)|\n+", text)
    out = []
    for p in parts:
        p = p.strip()
        if len(p.replace(" ", "")) >= 2:
            out.append(p)
    return out


def load_terms(path):
    if not path:
        return []
    terms = []
    for line in read_text(path).splitlines():
        t = line.split("#", 1)[0].strip()
        if t:
            terms.append(t)
    return terms


def has_explanation(sentence, term, next_sentence=""):
    if next_sentence.lstrip().startswith(NEXT_MARKS):
        return True
    after = sentence.split(term, 1)[1] if term in sentence else ""
    if re.match(r"\s*\([^)]*[가-힣][^)]*\)", after):
        return True
    return any(m in sentence for m in EXPLAIN_MARKS)


def find_terms(sentences, terms):
    """문장별로 풀지 않은 용어를 찾는다. 한 용어는 처음 나온 곳만 본다."""
    seen = set()
    issues = []
    for i, s in enumerate(sentences, 1):
        cands = [t for t in terms if t in s]
        for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{1,}", s):
            if w not in EN_STOP:
                cands.append(w)
        for t in cands:
            key = t.lower()
            if key in seen:
                continue
            seen.add(key)
            nxt = sentences[i] if i < len(sentences) else ""
            if not has_explanation(s, t, nxt):
                issues.append({"no": i, "term": t, "sentence": s})
    return issues


def long_sentences(sentences, max_len):
    return [{"no": i, "len": len(s.replace(" ", "")), "sentence": s}
            for i, s in enumerate(sentences, 1) if len(s.replace(" ", "")) > max_len]


def vague_words(sentences):
    out = []
    for i, s in enumerate(sentences, 1):
        hit = [v for v in VAGUE if v in s] + [name for name, rx in VAGUE_RE if rx.search(s)]
        if hit:
            out.append({"no": i, "words": hit, "sentence": s})
    return out


def _compact(text):
    return re.sub(r"[\s\.,·:;!?\"'“”‘’()\[\]<>\-]", "", text)


def copied_spans(mine, source, min_len=MIN_COPY):
    """공백·문장부호를 뺀 뒤 min_len 글자 이상 그대로 겹치는 구간을 찾는다."""
    a, b = _compact(mine), _compact(source)
    if len(a) < min_len or len(b) < min_len:
        return []
    grams = {}
    for j in range(len(b) - min_len + 1):
        grams.setdefault(b[j:j + min_len], j)
    spans, i = [], 0
    while i <= len(a) - min_len:
        g = a[i:i + min_len]
        if g in grams:
            j = grams[g]
            k = min_len
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                k += 1
            spans.append(a[i:i + k])
            i += k
        else:
            i += 1
    return spans


def check(text, terms=None, source=None, max_len=60):
    sents = split_sentences(text)
    r = {
        "sentences": len(sents),
        "terms": find_terms(sents, terms or []),
        "long": long_sentences(sents, max_len),
        "vague": vague_words(sents),
        "copied": copied_spans(text, source) if source else [],
        "max_len": max_len,
    }
    r["verdict"] = "통과" if not (r["terms"] or r["long"] or r["copied"] or len(r["vague"]) > 1) else "다듬기"
    return r


def to_markdown(r, name="내 설명"):
    out = ["# 설명 점검 — " + name, "",
           "- 판정: **{}**".format(r["verdict"]),
           "- 문장 {}개 · 풀지 않은 용어 {}개 · 긴 문장 {}개(>{}자) · 얼버무림 {}곳 · 교재 복사 {}곳".format(
               r["sentences"], len(r["terms"]), len(r["long"]), r["max_len"], len(r["vague"]), len(r["copied"])), ""]
    if r["terms"]:
        out += ["## 1. 풀지 않은 용어 — 12살이 \"그게 뭐예요?\"라고 물을 곳", ""]
        out += ["- [{}번 문장] **{}** — {}".format(x["no"], x["term"], x["sentence"]) for x in r["terms"]]
        out += ["", "→ 같은 문장 안에서 '~란 …', '즉 …', '(쉬운 풀이)'로 풀거나, 용어 없이 다시 씁니다.", ""]
    if r["long"]:
        out += ["## 2. 긴 문장 — 두 문장으로 나누기", ""]
        out += ["- [{}번 문장, {}자] {}".format(x["no"], x["len"], x["sentence"]) for x in r["long"]]
        out += [""]
    if r["vague"]:
        out += ["## 3. 얼버무림 말 — 아는 척이 숨는 곳", ""]
        out += ["- [{}번 문장] {} — {}".format(x["no"], ", ".join(x["words"]), x["sentence"]) for x in r["vague"]]
        out += ["", "→ '등'이 가리키는 나머지, '라고 한다'의 출처를 적거나 지웁니다.", ""]
    if r["copied"]:
        out += ["## 4. 교재 문장과 그대로 겹치는 구간 — 내 말로 바꾸기", ""]
        out += ["- " + s for s in r["copied"]]
        out += ["", "→ 외운 문장일 수 있습니다. 책을 덮고 다른 낱말로 다시 말해 봅니다.", ""]
    if r["verdict"] == "통과":
        out += ["기계 점검은 통과했습니다. 내용이 맞는지는 출처로 돌아가 확인하고, 실제 사람에게 설명해 봅니다.", ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="내 설명 점검(풀지 않은 용어·긴 문장·얼버무림·교재 복사)")
    ap.add_argument("file", help="내 설명 파일(.md/.txt)")
    ap.add_argument("--terms", help="전문용어 목록(한 줄에 하나)")
    ap.add_argument("--source", help="교재·원문 발췌(복사 여부 대조)")
    ap.add_argument("--max-len", type=int, default=60, help="긴 문장 기준 글자 수(공백 제외)")
    ap.add_argument("--report", help="결과를 저장할 .md 경로")
    ap.add_argument("--strict", action="store_true", help="'다듬기'면 종료코드 1")
    a = ap.parse_args(argv)
    text = read_text(a.file)
    src = read_text(a.source) if a.source else None
    r = check(text, load_terms(a.terms), src, a.max_len)
    md = to_markdown(r, Path(a.file).name)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(md + "\n", encoding="utf-8")
    sys.stdout.write(md + "\n")
    return 1 if (a.strict and r["verdict"] != "통과") else 0


if __name__ == "__main__":
    sys.exit(main())
