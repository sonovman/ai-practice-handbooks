# -*- coding: utf-8 -*-
"""진행 현황: S1~S7 산출물이 있는지, 사람 관문 G1~G4가 결정됐는지 보고 다음 할 일을 알려 준다.
사용: python tools/matter_status.py"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import utf8, ROOT

STEPS = [
    ("S1", "청구항 분해·기술 이해", ["work/T1/elements.md", "work/T2/check.md"], None),
    ("G1", "구성요소·용어·예비 쟁점 확정", [], "gates/G1.md"),
    ("S2·S3", "예비 쟁점·1차 질문지", ["work/T3/questions.csv", "work/T4/questions_review.md"], None),
    ("G2", "질문지 발송 승인", [], "gates/G2.md"),
    ("S4", "답변 반영·서면 공방 쟁점", ["case/answers.csv", "work/T5/issues_update.md"], None),
    ("S5·S7", "대리인 전달 요지서·공격 검토", ["work/T6/brief.md", "work/T7/attack.md"], None),
    ("G3", "요지서 전달 승인", [], "gates/G3.md"),
    ("S6", "대리인 서면 검수", ["work/T8/review.md"], None),
    ("G4", "검수 의견 확정", [], "gates/G4.md"),
]


def decided(p):
    if not p.exists():
        return None
    m = re.search(r"\[[xX✓]\]\s*(진행|보완|중단)", p.read_text(encoding="utf-8-sig"))
    return m.group(1) if m else None


def status(root=ROOT):
    root, rows, nxt = Path(root), [], None
    for sid, what, outs, gate in STEPS:
        if gate:
            d = decided(root / gate)
            s = f"결정: {d}" if d else "대기"
            done = d == "진행"
        else:
            have = [o for o in outs if (root / o).exists()]
            done = len(have) == len(outs)
            s = "완료" if done else (f"일부({len(have)}/{len(outs)})" if have else "시작 전")
        rows.append((sid, what, s))
        if not done and nxt is None:
            nxt = (sid, what)
    return rows, nxt


def main():
    utf8()
    rows, nxt = status()
    for sid, what, s in rows:
        print(f"{sid:6} {s:10} {what}")
    print(f"\n다음 할 일: {nxt[0]} {nxt[1]}" if nxt else "\n모든 단계 완료")
    return 0


if __name__ == "__main__":
    sys.exit(main())
