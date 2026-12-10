#!/usr/bin/env python3
"""발명신고서(Markdown)를 읽어 '기여자 인터뷰 질문지'와 '빈 기여 장부(CSV)'를 만듭니다 (핸드북 52).

  python tools/disclosure_interview.py inbox/발명신고서.md --sheet work/01-질문지.md --ledger work/ledger.csv

신고서는 아래 제목(##)이 있으면 됩니다. 이름이 조금 달라도 낱말로 찾습니다.
  # 발명의 명칭
  ## 해결하려는 과제   (문제·배경)
  ## 해결 수단        (핵심 구성·특징) — 글머리표(-, *, 1.) 한 줄이 요소 하나
  ## 디자인 요소      (외관) — 있으면 디자인 출원을 따로 판단
  ## 참여자           — "- 이름 | 소속 | 맡은 일" 형식

청구항이 아직 없는 신고 단계용입니다. 요소 = '발명의 핵심·본질'을 이루는 구체적 수단입니다.
표준 라이브러리만 씁니다.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

SECTION_KEYS = [
    ("problem", ("과제", "문제", "배경")),
    ("design", ("디자인", "외관")),
    ("solution", ("해결", "수단", "핵심", "구성", "특징")),
    ("people", ("참여", "기여자", "발명자", "창작자")),
]
MEANS_WORDS = ("구조", "배치", "형성", "포함", "결합", "단계", "알고리즘", "조성", "형상", "재질", "각도", "범위",
               "회로", "센서", "제어", "모듈", "부재", "홈", "리브", "브러시", "노즐", "유로", "코팅", "패턴", "곡면", "비율", "방식", "판단", "°", "mm", "rpm")
GOAL_WORDS = ("줄이", "줄인", "늘리", "높이", "낮추", "개선", "향상", "단축", "편하게", "쉽게", "좋게", "목표")
RATIO = re.compile(r"\d+\s*%")
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.*\S)\s*$")
LEDGER_COLUMNS = ["권리", "요소ID", "요소", "구분", "공지", "기여자", "소속", "기여유형", "협업", "증거", "메모"]


def parse(text):
    """신고서를 나눠 {'title', 'problem', 'solution':[...], 'design':[...], 'people':[...], 'other':[...]}."""
    d = {"title": "", "problem": [], "solution": [], "design": [], "people": [], "other": []}
    cur = "other"
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("# ") and not d["title"]:
            d["title"] = s[2:].strip()
            continue
        if s.startswith("##"):
            head = s.lstrip("#").strip()
            cur = "other"
            for key, words in SECTION_KEYS:
                if any(w in head for w in words):
                    cur = key
                    break
            continue
        if not s:
            continue
        m = BULLET.match(line)
        item = m.group(1) if m else s
        if cur in ("solution", "design", "people"):
            if m:
                d[cur].append(item)
            elif d[cur]:
                d[cur][-1] += " " + s  # 글머리표 다음 줄 이어 쓰기
            else:
                d[cur].append(item)
        else:
            d[cur].append(item)
    d["problem"] = " ".join(d["problem"])
    return d


def parse_person(item):
    parts = [p.strip() for p in item.split("|")]
    name = parts[0] if parts else item
    org = parts[1] if len(parts) > 1 else ""
    role = parts[2] if len(parts) > 2 else ""
    return name, org, role


def is_tool(name):
    n = name.lower().replace(" ", "")
    return n in ("ai", "인공지능", "생성형ai") or any(k in n for k in ("gpt", "claude", "gemini", "copilot"))


def goal_only(element):
    """수단 낱말 없이 목표 낱말만 있으면 True (목표 문장일 가능성)."""
    has_means = any(w in element for w in MEANS_WORDS)
    has_goal = any(w in element for w in GOAL_WORDS)
    return has_goal and not has_means


def warnings(d, text):
    w = []
    if not d["solution"]:
        w.append("'해결 수단' 요소가 없습니다. 발명의 핵심을 구체적 수단(구조·방법·조성·알고리즘) 2~5개로 적어 주세요.")
    for i, e in enumerate(d["solution"], 1):
        if goal_only(e):
            w.append("E{} '{}' — 목표·효과 문장일 수 있습니다. '무엇으로·어떻게'를 담은 수단으로 다시 쓰세요.".format(i, e))
    if RATIO.search(text):
        w.append("기여율(%) 표기가 있습니다. 비율 대신 '요소별로 누가 무엇을 처음 제안했는지'를 적어야 판단할 수 있습니다.")
    if not d["people"]:
        w.append("참여자 목록이 없습니다. 회의 참석자·외부 협력자·AI 도구 사용 여부까지 적어 주세요.")
    for item in d["people"]:
        name, org, role = parse_person(item)
        if not is_tool(name) and any(k in (org + role) for k in ("외부", "협력", "공급", "대학", "에이전시", "고객")):
            w.append("외부 참여자 '{}' — 발명 귀속(양도) 계약이 있는지 확인하세요.".format(name))
        if is_tool(name):
            w.append("'{}'은(는) 도구입니다. 발명자 목록이 아니라 'AI 사용 기록'으로 옮기세요.".format(name))
    return w


ROLE_Q = [
    (("팀장", "PM", "임원", "소장", "책임자"), "목표·일정·예산 외에, 어떤 요소의 '구체적 수단'을 직접 낸 적이 있나요? 있다면 요소와 기록을 알려 주세요."),
    (("시작", "제작", "가공", "시험", "측정", "모델링", "렌더", "도면"), "받은 도면·지시대로 만든 것 외에, 만들다 생긴 문제를 새 방법으로 해결한 적이 있나요? 그 방법이 요소에 들어갔나요?"),
    (("공급", "협력", "벤더", "업체"), "알려 준 내용이 업계에 알려진 소재·부품 설명이었나요, 아니면 우리 문제에 맞춘 새 구조·조건이었나요?"),
    (("디자인", "디자이너"), "외관의 어떤 형태(실루엣·비례·면 구성)를 처음 스케치했나요? 그 형태가 기능 구조도 바꿨나요?"),
    (("대학", "교수", "연구소"), "공동연구 계약·발표 일정이 어떻게 되나요? 어떤 수치·조건을 실험으로 찾아 주었나요?"),
    (("고객", "사용자"), "불편을 말한 수준인가요, 구체적 구조를 제안한 수준인가요?"),
]


def build_sheet(d, warns):
    L = ["# 기여자 인터뷰 질문지 — {}".format(d["title"] or "(명칭 없음)"), "",
         "> 한 번에 한 질문씩 묻고, 답마다 '누가·언제·어떤 기록'을 받습니다. 답은 기여 장부(ledger.csv)에 한 줄씩 적습니다.", ""]
    L += ["## 0. 신고서 점검", ""]
    L += ["- " + x for x in warns] if warns else ["- 형식상 문제 없음"]
    L += ["", "## 1. 발명의 본질 확인 (청구항 대신)", "",
          "1. 기존 제품·기술은 무엇이 문제였나요? (과제: {})".format(d["problem"] or "신고서에 없음 — 먼저 적기"),
          "2. 이 발명이 없다면 기존 기술과 무엇이 같아지나요? 그 차이를 만드는 수단 2~5개는 무엇인가요?",
          "3. 아래 요소 중 하나를 빼면 과제가 풀리지 않는 것은 무엇인가요? (핵심/부가 구분)",
          "4. 이미 시장·논문·공급사 카탈로그에 있는 요소가 있나요? (공지 예/아니오/모름)", ""]
    L += ["## 2. 요소별 착상자 추적", ""]
    items = [("E", e) for e in d["solution"]] + [("D", e) for e in d["design"]]
    counters = {"E": 0, "D": 0}
    for p, e in items:
        counters[p] += 1
        eid = "{}{}".format(p, counters[p])
        L += ["### {} {}".format(eid, e), ""]
        if p == "E" and goal_only(e):
            L += ["- (목표·효과 문장으로 보입니다. 먼저 '무엇으로·어떻게'로 다시 쓰고, 수단이 아니면 요소에서 빼세요.)"]
        L += ["- 이 {} **처음 구체적으로** 말하거나 그린 사람은 누구인가요? (목표만 말한 사람과 구분)".format("형태를" if p == "D" else "수단을"),
              "- 언제, 어떤 기록(회의록·연구노트·스케치·커밋·메일)에 남아 있나요?"]
        if p == "D":
            L += ["- 스케치·모형·시안 검토로 형태를 구체화하거나, 수정·보완을 구체적으로 요청·지도한 사람은 누구인가요?",
                  "- 3D 모델·도면·금형을 지시대로 만든 사람이 바꾼 것은 흔한 조정이었나요, 미감을 바꾼 새 형태였나요?"]
        else:
            L += ["- 다른 사람이 이를 바꾸거나 보완했나요? 그 변경은 흔히 하는 조정이었나요, 새 수단이었나요?",
                  "- 시제품·실험 중 예상 못한 문제를 누가 새 방법으로 풀었나요?"]
        L += ["- 관련된 사람들은 같은 목표를 알고 서로 소통했나요? (협업 예/아니오)", ""]
    L += ["## 3. 참여자별 확인", ""]
    if d["people"]:
        for item in d["people"]:
            name, org, role = parse_person(item)
            if is_tool(name):
                L.append("- **{}** — 도구입니다. 참여자에서 빼고, 출력을 고르고 고친 사람을 해당 요소에서 물으세요.".format(name))
                continue
            qs = [q for keys, q in ROLE_Q if any(k in (org + role) for k in keys)]
            q = qs[0] if qs else "어느 요소의 구체적 수단을 직접 냈나요? 아니면 목표 제시·관리·지시받은 구현·자료 제공이었나요?"
            L.append("- **{}** ({}{}) — {}".format(name, org or "소속 미기재", " · " + role if role else "", q))
    else:
        L.append("- 참여자 목록을 먼저 받습니다.")
    L += ["", "## 4. 마무리", "",
          "- AI 도구를 썼다면 프롬프트·출력·사람이 고른 것과 고친 것을 날짜와 함께 남겼나요?",
          "- 외부인과 나눈 내용이 요소에 들어갔다면, 미팅 날짜·자료·계약(NDA·귀속 조항)을 알려 주세요.",
          "- 장부를 채운 뒤 `python tools/inventorship_ledger.py work/ledger.csv --report work/03-판별.md`로 잠정 판별합니다.", ""]
    return "\n".join(L)


def build_ledger(d, path):
    rows = []
    for i, e in enumerate(d["solution"], 1):
        memo = "목표 문장일 수 있음 — 수단으로 다시 쓰거나 지우기" if goal_only(e) else ""
        rows.append({"권리": "특허", "요소ID": "E{}".format(i), "요소": e, "구분": "핵심", "공지": "모름", "메모": memo})
    for i, e in enumerate(d["design"], 1):
        rows.append({"권리": "디자인", "요소ID": "D{}".format(i), "요소": e, "구분": "핵심", "공지": "모름"})
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in LEDGER_COLUMNS})
    return len(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="발명신고서 → 인터뷰 질문지 + 빈 기여 장부")
    ap.add_argument("disclosure")
    ap.add_argument("--sheet", help="질문지 Markdown 저장 경로")
    ap.add_argument("--ledger", help="빈 기여 장부 CSV 저장 경로")
    a = ap.parse_args(argv)
    text = Path(a.disclosure).read_text(encoding="utf-8-sig")
    d = parse(text)
    warns = warnings(d, text)
    sheet = build_sheet(d, warns)
    if a.sheet:
        Path(a.sheet).write_text(sheet, encoding="utf-8")
    if a.ledger:
        n = build_ledger(d, a.ledger)
        sys.stderr.write("빈 장부 {}줄 → {}\n".format(n, a.ledger))
    sys.stdout.write(sheet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
