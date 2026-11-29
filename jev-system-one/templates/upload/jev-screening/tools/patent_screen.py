#!/usr/bin/env python3
"""patent_screen.py — 공개특허 목록(CSV)을 Jev로 1차 스크리닝·분류해 사람 검토 순서를 정함 (표준 라이브러리만)

흐름: CSV 한 줄 = 특허 1건 → 필요한 칸만 state로 → 질문(spec) 병렬 판단 → 코드가 기준값으로 분기
      → 결과 CSV(엑셀용) + 요약 보고서(md). 판단의 결합·개수·비용 계산은 모두 코드가 합니다.

분기(기본값은 spec의 routing에서 바꿈):
  in_scope < drop_below                         → 제외(노이즈)
  in_scope ≥ keep_above 이고 overlap ≥ risk_review → 변리사 우선 검토
  in_scope ≥ keep_above                         → 포함
  그 밖                                          → 사람 확인(애매)
  기술분야: 동반 Noul < 0.5 이거나 Choice 신뢰도 < choice_conf_min → '미분류(확인)'

사용 예:
  python tools/patent_screen.py data/sample-patents.csv --spec specs/patent-screen.json --mock --out work/
  python tools/patent_screen.py data/내보내기.csv --spec specs/patent-screen.json --out work/ --limit 20
  python tools/patent_screen.py ... --order-check 5     # 선택지 순서를 뒤집어 다시 물어 일관성 점검
※ 공개된 공보만 보내세요. 미공개 발명·의뢰인 자료는 외부 API로 보내지 않습니다.
"""
import argparse
import csv
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jev_client as jc  # noqa: E402

DEFAULT_ROUTING = {"drop_below": 0.2, "keep_above": 0.8, "risk_review": 1.5, "choice_conf_min": 0.3,
                   "max_state_chars": 4000}


def read_rows(path):
    for enc in ("utf-8-sig", "cp949"):
        try:
            with open(path, encoding=enc, newline="") as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    raise RuntimeError("CSV 인코딩을 읽지 못했습니다(UTF-8 또는 CP949로 저장)")


def make_state(row, fields, max_chars):
    st = {}
    for key, col in fields.items():
        v = (row.get(col) or "").strip()
        if v:
            st[key] = v[:max_chars]
    return st


def reversed_choice(questions, qid):
    q = dict(questions[qid])
    q["criteria"] = dict(reversed(list(q["criteria"].items())))
    return dict(questions, **{qid: q})


def decide(ans, r):
    ins = ans.get("in_scope", {}).get("noul")
    ov = ans.get("overlap", {}).get("score")
    if ins is None:
        return "사람 확인(애매)"
    if ins < r["drop_below"]:
        return "제외(노이즈)"
    if ins >= r["keep_above"] and ov is not None and ov >= r["risk_review"]:
        return "변리사 우선 검토"
    if ins >= r["keep_above"]:
        return "포함"
    return "사람 확인(애매)"


def domain_of(ans, r):
    d = ans.get("tech_domain")
    if not d:
        return ""
    fits = ans.get("domain_fits", {}).get("noul", 1.0)
    if fits < 0.5 or d.get("confidence", 0) < r["choice_conf_min"]:
        return "미분류(확인)"
    return d["choice"]


def screen(rows, spec, mock=False, limit=None, order_check=0, caller=None):
    fields = spec["fields"]
    idc = spec.get("id_column", "번호")
    r = dict(DEFAULT_ROUTING, **spec.get("routing", {}))
    qs = spec["questions"]
    caller = caller or (lambda st, q: jc.run(st, q, spec.get("model", jc.DEFAULT_MODEL), mock=mock))
    out, tokens, mismatches = [], 0, []
    for i, row in enumerate(rows[:limit] if limit else rows):
        st = make_state(row, fields, r["max_state_chars"])
        res = caller(st, qs)
        tokens += (res.get("usage") or {}).get("input_tokens") or jc.est_tokens({"state": st, "questions": qs})
        ans = res["answers"]
        rec = {"번호": row.get(idc, f"#{i+1}"), "명칭": row.get(fields.get("title", ""), "")[:60],
               "판정": decide(ans, r), "기술분야": domain_of(ans, r)}
        if "in_scope" in ans:
            rec["대상기술_확률"] = ans["in_scope"]["noul"]
        if "overlap" in ans:
            rec["겹침_점수"] = ans["overlap"]["score"]
            rec["겹침_신뢰도"] = ans["overlap"].get("confidence")
        if "tech_domain" in ans:
            rec["분야_신뢰도"] = ans["tech_domain"].get("confidence")
        if order_check and i < order_check and "tech_domain" in qs:
            res2 = caller(st, reversed_choice(qs, "tech_domain"))
            tokens += (res2.get("usage") or {}).get("input_tokens") or 0
            a, b = ans["tech_domain"]["choice"], res2["answers"]["tech_domain"]["choice"]
            rec["순서점검"] = "일치" if a == b else f"불일치({a}↔{b})"
            if a != b:
                mismatches.append(rec["번호"])
        out.append(rec)
    return out, tokens, mismatches, r


ORDER = ["변리사 우선 검토", "사람 확인(애매)", "포함", "제외(노이즈)"]


def write_outputs(recs, tokens, mismatches, r, outdir, mock, spec_name):
    os.makedirs(outdir, exist_ok=True)
    recs = sorted(recs, key=lambda x: (ORDER.index(x["판정"]), -(x.get("겹침_점수") or 0)))
    cols = []
    for rec in recs:
        for k in rec:
            if k not in cols:
                cols.append(k)
    csv_path = os.path.join(outdir, "screen-result.csv")
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(recs)
    cnt = {k: sum(1 for x in recs if x["판정"] == k) for k in ORDER}
    dom = {}
    for x in recs:
        if x["판정"] != "제외(노이즈)":
            dom[x["기술분야"]] = dom.get(x["기술분야"], 0) + 1
    lines = ["# 공개특허 1차 스크리닝 결과", ""]
    if mock:
        lines += ["> ⚠ **모의(mock) 응답으로 만든 결과입니다 — 실제 Jev 판단이 아닙니다.** 흐름·분기·보고서 형식 확인용.", ""]
    lines += [f"- 작성: {datetime.date.today().isoformat()} · 질문 설계: `{spec_name}` · 대상 {len(recs)}건",
              f"- 기준값: 제외 < {r['drop_below']} · 포함 ≥ {r['keep_above']} · 우선 검토 겹침 ≥ {r['risk_review']} · 분야 신뢰도 ≥ {r['choice_conf_min']}",
              f"- 입력 토큰 {tokens:,} → 예상 비용 약 ${jc.est_cost(tokens):.4f} (입력 100만 토큰당 ${jc.PRICE_PER_MTOK}, 출력 무료 기준)", "",
              "## 판정별 건수", "", "| 판정 | 건수 | 다음 할 일 |", "|---|---|---|"]
    todo = {"변리사 우선 검토": "전문 검토(청구항 대비표 작성)", "사람 확인(애매)": "요약·청구항 직접 읽고 포함/제외 결정",
            "포함": "모집단에 포함(표본 몇 건은 사람이 확인)", "제외(노이즈)": "제외(표본 몇 건은 사람이 확인)"}
    for k in ORDER:
        lines.append(f"| {k} | {cnt[k]} | {todo[k]} |")
    lines += ["", "## 기술분야 분포(제외 건 빼고)", "", "| 분야 | 건수 |", "|---|---|"]
    for k, v in sorted(dom.items(), key=lambda kv: -kv[1]):
        lines.append(f"| {k or '-'} | {v} |")
    if any("순서점검" in x for x in recs):
        n = sum(1 for x in recs if "순서점검" in x)
        lines += ["", f"## 선택지 순서 점검: {n}건 중 불일치 {len(mismatches)}건" + (" — " + ", ".join(mismatches) if mismatches else ""),
                  "불일치가 잦으면 선택지 설명을 더 분명히 쓰거나, 해당 건은 사람이 분류합니다."]
    lines += ["", "## 우선 검토 목록", "", "| 번호 | 명칭 | 겹침 점수 | 분야 |", "|---|---|---|---|"]
    for x in recs:
        if x["판정"] == "변리사 우선 검토":
            lines.append(f"| {x['번호']} | {x['명칭']} | {x.get('겹침_점수', '')} | {x['기술분야']} |")
    lines += ["", "※ '겹침 점수'는 검토 순서를 정하는 신호일 뿐 침해·무효 판단이 아닙니다. 최종 판단은 변리사가 합니다."]
    md_path = os.path.join(outdir, "screen-report.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return csv_path, md_path, cnt


def main(argv=None):
    ap = argparse.ArgumentParser(description="공개특허 CSV → Jev 1차 스크리닝")
    ap.add_argument("csv")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", default="work")
    ap.add_argument("--mock", action="store_true", help="키 없이 모의 응답(실제 Jev 아님)")
    ap.add_argument("--limit", type=int, help="앞에서 N건만(처음엔 20건 정도로 시험)")
    ap.add_argument("--order-check", type=int, default=0, help="앞 N건은 선택지 순서를 뒤집어 한 번 더 물음")
    a = ap.parse_args(argv)
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    rows = read_rows(a.csv)
    try:
        recs, tokens, mm, r = screen(rows, spec, a.mock, a.limit, a.order_check)
    except RuntimeError as e:
        print("오류: " + str(e))
        return 2
    c, m, cnt = write_outputs(recs, tokens, mm, r, a.out, a.mock, os.path.basename(a.spec))
    print(f"{len(recs)}건 처리 — " + " · ".join(f"{k} {v}" for k, v in cnt.items()))
    print(f"결과: {c}\n보고서: {m}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
