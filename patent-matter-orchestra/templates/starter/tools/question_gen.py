# -*- coding: utf-8 -*-
"""S3·S4 엔지니어 질문지: 쟁점표(case/issues.csv)의 need_tech 칸에서 질문지를 만들고, 질문 문장을 점검한다.
사용: python tools/question_gen.py make [--issues case/issues.csv] [--out work/T3]
      python tools/question_gen.py lint work/T3/questions.csv
질문 번호는 쟁점 번호를 따른다(I-02의 첫 질문 → Q-02-1). 쟁점이 늘어도 번호가 밀리지 않는다."""
import argparse, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_csv, read_json, write_csv, write_text, split_bar, report, ROOT

FIELDS = ["q_id", "issue", "element", "context", "question", "evidence_wanted", "to", "due"]
LEGAL = ("침해", "권리범위", "진보성", "신규성", "균등", "무효", "속하는지", "속한다", "자명")
LEADING = ("이죠", "맞죠", "아니죠", "않습니까", "지 않나요", "겠죠", "그렇죠", "당연히")


def plain(issue):
    """쟁점 문장을 엔지니어가 읽을 말로: 따옴표 속 청구항 용어는 남기고 법률 용어를 뺀다."""
    s = re.sub(r"\[가설\]\s*", "", issue)
    for w in LEGAL:
        s = s.replace(w, "")
    return " ".join(s.split())


def make(issues, due=""):
    out = []
    for r in issues:
        needs = split_bar(r.get("need_tech"))
        if not needs:
            continue
        num = re.sub(r"\D", "", r["id"]).zfill(2)
        for k, need in enumerate(needs, 1):
            out.append({
                "q_id": f"Q-{num}-{k}", "issue": r["id"], "element": r.get("element", ""),
                "context": plain(r.get("issue", "")),
                "question": f"{need} — 실제로 어떻게 되어 있는지 알려 주세요. 모르면 '모름', 짐작이면 '추정'이라고 적어 주세요.",
                "evidence_wanted": "도면·사진·시험 기록·설계 변경 이력 중 있는 것",
                "to": "", "due": due})
    return out


def lint(rows):
    res, seen = [], set()
    for r in rows:
        q, loc = r.get("question", ""), r.get("q_id", "?")
        if loc in seen:
            res.append(("실패", loc, "질문 번호 중복"))
        seen.add(loc)
        hit = [w for w in LEGAL if w in q]
        if hit:
            res.append(("실패", loc, f"엔지니어에게 법적 판단을 묻는 말: {', '.join(hit)} — 사실(구조·치수·작동·시험)을 묻기"))
        lead = [w for w in LEADING if w in q]
        if lead:
            res.append(("주의", loc, f"답을 정해 놓은 질문으로 읽힘: {', '.join(lead)}"))
        if q.count("?") > 1 or len(re.findall(r"그리고|또한|아울러", q)) > 1:
            res.append(("주의", loc, "한 질문에 여러 가지를 물음 — 나누기"))
        if len(q) > 160:
            res.append(("주의", loc, f"질문이 김({len(q)}자)"))
        if not r.get("evidence_wanted"):
            res.append(("주의", loc, "근거자료 요청 칸이 비어 있음"))
        if not r.get("element"):
            res.append(("주의", loc, "대상 구성이 비어 있음"))
    return res


def to_md(rows, matter=""):
    head = (f"# 기술 확인 질문지 {matter}\n\n"
            "이 질문지는 사건 대응을 위해 **사실**을 확인하려는 것입니다. 법적 판단은 묻지 않습니다.\n"
            "모르는 것은 '모름', 짐작은 '추정'으로 적어 주시고, 근거자료(도면·사진·시험 기록)를 함께 주세요.\n"
            "이 문서와 답변은 사건 담당자 외에 전달하지 말아 주세요.\n\n")
    body = ""
    for r in rows:
        body += (f"## {r['q_id']} (구성 {r['element']})\n- 배경: {r['context']}\n- 질문: {r['question']}\n"
                 f"- 근거자료: {r['evidence_wanted']}\n- 답변:\n- 답변자 / 날짜:\n- 확인 정도: 확인 · 추정 · 모름\n\n")
    return head + body


def main():
    utf8()
    a = argparse.ArgumentParser()
    sub = a.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--issues", default=str(ROOT / "case/issues.csv"))
    m.add_argument("--out", default=str(ROOT / "work/T3"))
    m.add_argument("--due", default="")
    l = sub.add_parser("lint")
    l.add_argument("csv")
    n = a.parse_args()
    if n.cmd == "make":
        rows = make(read_csv(n.issues), n.due)
        out = Path(n.out)
        write_csv(out / "questions.csv", rows, FIELDS)
        mf = ROOT / "case/matter.json"
        write_text(out / "questions.md", to_md(rows, read_json(mf)["matter"] if mf.exists() else ""))
        print(f"질문 {len(rows)}개 → {out / 'questions.md'}")
        return report(lint(rows), "질문 점검")
    return report(lint(read_csv(n.csv)), "질문 점검")


if __name__ == "__main__":
    sys.exit(main())
