# -*- coding: utf-8 -*-
"""데스크톱 앱(Claude·ChatGPT 프로젝트, M365 Copilot 에이전트)에 올릴 지식 파일 K1~K6을 case/와 스킬에서 만든다.
record/internal/과 work/ 초안은 넣지 않는다. Copilot 업로드용으로 같은 내용을 .txt로도 만들 수 있다.
사용: python tools/build_knowledge.py desktop/knowledge        (md)
      python tools/build_knowledge.py desktop/knowledge-txt txt"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, read_csv, read_json, read_text, write_text, ROOT

SK = ROOT / ".agents/skills/patent-matter-orchestra/references"


def table(rows, cols, heads=None):
    if not rows:
        return "(없음)\n"
    h = heads or cols
    out = ["| " + " | ".join(h) + " |", "|" + "---|" * len(h)]
    out += ["| " + " | ".join((r.get(c, "") or "").replace("|", "/") for c in cols) + " |" for r in rows]
    return "\n".join(out) + "\n"


def build(root=ROOT):
    root = Path(root)
    m = read_json(root / "case/matter.json")
    k = {}
    k["K1_사건개요와_기한"] = (
        f"# K1 사건 개요와 기한 — {m['matter']}\n\n- 절차: {m.get('stage')} · {m.get('forum', '')}\n- 사건: {m['title']}\n"
        f"- **우리**: {m['us']['role']} {m['us']['name']} — {m['us'].get('note', '')}\n"
        f"- **상대방**: {m['them']['role']} {m['them']['name']} — {m['them'].get('note', '')}\n"
        f"- 대리인: {m.get('agent', '')}\n- 대상: {m.get('claim', '')}\n- 기록 위치: {m.get('record_root', '')}\n\n## 기한\n"
        + table(m.get("deadlines", []), ["date", "what", "source"], ["날짜", "할 일", "출처"])
        + "\n## 관련 사건\n" + table(m.get("related", []), ["case", "what", "exhibit"], ["사건", "내용", "호증"]))
    el = read_csv(root / "work/T1/elements.csv")
    k["K2_구성요소와_부호"] = ("# K2 구성요소와 부호\n\n"
                           + (table(el, ["id", "kind", "text", "paragraphs", "figures", "meaning"], ["구성", "종류", "문언", "문단", "도면", "의미"])
                              if el else "(claim_split.py를 먼저 실행하세요)\n")
                           + "\n## 부호\n" + table(read_csv(root / "case/terms.csv"), ["numeral", "name"], ["부호", "이름"]))
    k["K3_쟁점표"] = "# K3 쟁점표\n\n" + table(read_csv(root / "case/issues.csv"),
        ["id", "phase", "element", "issue", "our_position", "their_position", "source", "decision"],
        ["번호", "단계", "구성", "쟁점", "우리", "상대방", "원문 위치", "결정"])
    k["K4_질문지와_답변"] = ("# K4 질문지와 엔지니어 답변\n\n## 질문지\n"
        + table(read_csv(root / "case/questions.csv"), ["q_id", "issue", "element", "question"], ["질문", "쟁점", "구성", "내용"])
        + "\n## 답변\n" + table(read_csv(root / "case/answers.csv"), ["q_id", "answer", "respondent", "date", "evidence", "confidence"],
                                ["질문", "답변", "답변자", "날짜", "근거자료", "확인 정도"])
        + "\n## 다투는 수치\n" + table(read_csv(root / "case/facts.csv"), ["id", "subject", "value", "unit", "source"], ["번호", "대상", "값", "단위", "출처"]))
    k["K5_판례와_종전진술"] = ("# K5 판례 확인 상태와 종전 진술\n\n'원문확인'이 아닌 판례는 쓰지 않는다.\n\n"
        + table(read_csv(root / "case/citations.csv"), ["case", "court", "point", "status"], ["사건", "법원", "쟁점", "상태"])
        + "\n## 우리가 다른 절차에서 한 진술\n" + table(read_csv(root / "case/prior_statements.csv"), ["matter", "doc", "page", "quote", "premise"],
                                                ["사건", "문서", "면", "진술", "전제"]))
    k["K6_운영지침"] = "# K6 운영지침\n\n" + "\n\n".join(read_text(SK / f) for f in ("desktop-mode.md", "interview.md", "brief-format.md", "review-method.md"))
    return k


def main():
    utf8()
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "desktop/knowledge")
    ext = sys.argv[2] if len(sys.argv) > 2 else "md"
    for name, body in build().items():
        write_text(out / f"{name}.{ext}", body)
    print(f"지식 파일 6개 → {out} (.{ext})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
