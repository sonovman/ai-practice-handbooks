#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""assessment_lint.py — 평가 설계안 점검 (표준 라이브러리만)

설계 JSON(examples/assessment-plan.json 형식)을 읽어 공정성·타당성 기본 요건을 본다.
오류(반드시 고침)
  · 역량마다 서로 다른 평가 방법이 2개 미만
  · 단계에 AI 사용 규칙(허용·제한·금지)이 없음
  · 최종 결정을 사람이 하지 않음(human_decision != true), 합계로 등급 자동 판정(auto_grade)
  · 채점하는 역량에 1·3·5점 앵커가 없음
  · 채점 단계의 평가자 2명 미만
  · 함정 초안(A) 단계가 있는데 정답 키를 잠그지 않음
  · 지원자 안내(notice.ai_rules) 없음
  · 직무와 무관한 기준(구독·학교·나이·성별·출신·가족·종교·외모·혼인) 사용
경고(검토 권장)
  · 가중치 합이 1이 아님 · 학습 습관(D1)을 선발 점수에 넣음 · 가명 처리 안 함
  · 보관 기간 없음 · 자동화된 처리가 있는데 설명 절차 없음 · 편의 제공 절차 없음

사용: python tools/assessment_lint.py 설계.json
종료 코드: 0 통과 · 1 경고만 · 2 오류 있음
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_json, setup_stdout  # noqa: E402

AI_RULES = {"허용", "제한", "금지", "allowed", "limited", "banned"}
FORBIDDEN = ["구독", "학교", "학벌", "출신", "나이", "연령", "성별", "가족", "종교", "외모", "혼인", "subscription"]
SCORING_METHODS = {"A", "B", "C", "D"}


def lint(plan):
    errors, warns = [], []
    comps = plan.get("competencies", [])
    codes = [c.get("code", "").upper() for c in comps]
    stages = plan.get("stages", [])
    if not comps:
        errors.append("competencies가 비어 있습니다.")
    if not stages:
        errors.append("stages가 비어 있습니다.")

    methods_by = {c: set() for c in codes}
    for i, s in enumerate(stages, 1):
        nm = s.get("name", "단계%d" % i)
        rule = str(s.get("ai_use", "")).strip()
        if rule not in AI_RULES:
            errors.append("[%s] ai_use가 없거나 허용·제한·금지가 아닙니다." % nm)
        elif not str(s.get("ai_reason", "")).strip():
            warns.append("[%s] AI 사용 규칙의 이유(ai_reason)를 적어 지원자에게 알리세요." % nm)
        m = str(s.get("method", "")).upper()
        for c in s.get("measures", []):
            c = c.upper()
            if c in methods_by and m:
                methods_by[c].add(m)
            elif c not in methods_by:
                warns.append("[%s] measures의 %s는 competencies에 없습니다." % (nm, c))
        if m in SCORING_METHODS and int(s.get("raters", 0)) < 2:
            errors.append("[%s] 평가자가 2명 미만입니다." % nm)
        if m == "A" and not plan.get("answer_key_locked"):
            errors.append("[%s] 함정 초안 과제가 있는데 answer_key_locked가 true가 아닙니다." % nm)

    for c, ms in methods_by.items():
        if c == "D1":
            continue
        if len(ms) < 2:
            errors.append("%s: 서로 다른 평가 방법이 %d개입니다(2개 이상)." % (c, len(ms)))

    rubric = plan.get("rubric", {})
    for c in codes:
        if c == "D1":
            continue
        r = rubric.get(c, {})
        missing = [k for k in ("1", "3", "5") if not str(r.get(k, "")).strip()]
        if missing:
            errors.append("%s: 채점 앵커 %s점이 없습니다." % (c, "·".join(missing)))

    if plan.get("human_decision") is not True:
        errors.append("human_decision이 true가 아닙니다. 합격·등급은 사람이 정해야 합니다.")
    if str(plan.get("auto_grade", "")).strip():
        errors.append("auto_grade: 합계 점수로 등급 라벨을 자동으로 붙이지 않습니다. 항목별 프로파일과 근거로 사람이 정합니다.")

    notice = plan.get("notice", {})
    if not notice.get("ai_rules"):
        errors.append("notice.ai_rules가 없습니다. 단계별 AI 사용 규칙을 지원자에게 미리 알리세요.")
    if notice.get("automated_processing") and not notice.get("explanation_process"):
        warns.append("자동화된 처리가 있는데 설명·재검토 절차(notice.explanation_process)가 없습니다.")
    if not notice.get("accommodation"):
        warns.append("편의 제공 절차(notice.accommodation)가 없습니다.")

    blob = json.dumps(plan.get("criteria_extra", []), ensure_ascii=False) + json.dumps(rubric, ensure_ascii=False)
    blob += json.dumps([c.get("name", "") for c in comps], ensure_ascii=False)
    hit = sorted({w for w in FORBIDDEN if w in blob})
    if hit:
        errors.append("직무와 무관한 기준이 보입니다: %s" % ", ".join(hit))

    ws = [float(c.get("weight", 0)) for c in comps if c.get("code", "").upper() != "D1"]
    if ws and abs(sum(ws) - 1.0) > 0.01:
        warns.append("가중치 합이 %.2f입니다(1.00 권장)." % sum(ws))
    if "D1" in codes:
        warns.append("D1(학습 습관)은 육성 항목입니다. 선발 점수에서 빼는 것을 권합니다.")

    data = plan.get("data", {})
    if not data.get("pseudonymize"):
        warns.append("외부 AI에 넣는 자료의 가명 처리(data.pseudonymize)가 꺼져 있습니다.")
    if not data.get("retention_days"):
        warns.append("과정 로그·평가 기록의 보관 기간(data.retention_days)이 없습니다.")
    return errors, warns


def main(argv=None):
    setup_stdout()
    ap = argparse.ArgumentParser(description="평가 설계안 점검")
    ap.add_argument("plan")
    a = ap.parse_args(argv)
    try:
        plan = read_json(a.plan)
    except (OSError, ValueError) as e:
        print("입력 오류: %s" % e)
        return 2
    errors, warns = lint(plan)
    print("평가 설계 점검 — %s" % plan.get("job", os.path.basename(a.plan)))
    for e in errors:
        print("  [오류] " + e)
    for w in warns:
        print("  [경고] " + w)
    print("결과: 오류 %d · 경고 %d" % (len(errors), len(warns)))
    return 2 if errors else (1 if warns else 0)


if __name__ == "__main__":
    sys.exit(main())
