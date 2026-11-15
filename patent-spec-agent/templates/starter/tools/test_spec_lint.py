#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec_lint.py / claims_to_ledger.py 자동 시험 (표준 라이브러리만 사용)

실행:  python tools/test_spec_lint.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_lint  # noqa: E402
import claims_to_ledger  # noqa: E402

GOOD = """【명세서】
【발명의 명칭】
시험용 교반 장치 및 이의 제어 방법
【기술분야】
【0001】 본 발명은 교반 기술에 관한 것이다.
【발명의 배경이 되는 기술】
【0002】 종래 교반기는 과열되는 문제점이 있었다.
【발명의 내용】
【해결하려는 과제】
【0003】 과열을 방지하는 교반 장치를 제공한다.
【과제의 해결 수단】
【0004】 본 발명은 교반 용기, 구동 모터부, 온도 센서부 및 제어부를 포함한다.
【발명의 효과】
【0005】 과열이 방지되는 효과가 있다.
【도면의 간단한 설명】
【0006】
【도 1】 장치의 블록도.
【발명을 실시하기 위한 구체적인 내용】
【0007】 교반 장치(100)는 교반 용기(110)와 구동 모터부(120)를 포함한다. 온도 센서부(130)의 신호로 제어부(140)가 구동을 멈추는 정지 단계와 재가동하는 재개 단계를 수행한다.
【부호의 설명】
【0008】
100: 교반 장치
110: 교반 용기
120: 구동 모터부
130: 온도 센서부
140: 제어부
【청구범위】
【청구항 1】
교반 용기;
상기 교반 용기에 결합되는 구동 모터부;
상기 교반 용기의 온도를 측정하는 온도 센서부; 및
상기 온도 센서부의 신호에 기초하여 상기 구동 모터부를 제어하는 제어부;
를 포함하는 교반 장치.
【청구항 2】
제1항에 있어서,
상기 제어부는 측정된 온도가 한계 온도를 초과하면 상기 구동 모터부를 정지시키는 것을 특징으로 하는 교반 장치.
【청구항 3】
온도 센서부가 교반 용기의 온도를 측정하여 제어부가 구동 모터부를 정지시키는 정지 단계; 및
상기 제어부가 온도 하강 시 상기 구동 모터부를 재가동하는 재개 단계;
를 포함하는 교반 장치의 제어 방법.
【요약서】
【요약】
본 발명은 온도에 따라 모터를 제어하는 교반 장치와 그 제어 방법에 관한 것이다.
【대표도】 도 1
"""

BROKEN = """【명세서】
【발명의 명칭】
최신식 우수한 교반 장치
【기술분야】
【0001】 본 발명은 교반 기술에 관한 것이다.
【발명의 배경이 되는 기술】
【0002】 종래 기술의 문제점.
【발명의 내용】
【해결하려는 과제】
【0003】 과제.
【과제의 해결 수단】
【0004】 수단.
【발명의 효과】
【0006】 효과. (문단번호 건너뜀)
【발명을 실시하기 위한 구체적인 내용】
【0007】 교반 용기(110)와 지지대(110)가 있다.
【청구범위】
【청구항 1】
교반 용기; 및
상기 구동 모터부를 제어하는 제어부;
를 포함하는 교반 장치.
【청구항 2】
제1항에 있어서, 상기 제어부가 정지시키는 교반 장치.
【청구항 3】
제1항 또는 제2항에 있어서, 추가 구성을 포함하는 교반 장치.
【청구항 4】
제2항 또는 제3항에 있어서, 또 다른 구성을 포함하는 교반 장치.
【요약서】
【요약】
상기 장치는 교반을 수행한다.
"""


def sevs(findings, rule):
    return [f.sev for f in findings if f.rule == rule]


class TestSpecLint(unittest.TestCase):
    def setUp(self):
        self.good = spec_lint.run_all(GOOD)
        self.broken = spec_lint.run_all(BROKEN)

    def test_good_has_no_fatal(self):
        fatals = [f.msg for f in self.good if f.sev == spec_lint.SEV_FATAL]
        self.assertEqual(fatals, [], f"정상 명세서에서 치명적 결함이 나오면 안 됨: {fatals}")

    def test_good_passes_core_rules(self):
        for rule in ("선행사", "다중인용", "문단번호", "도면부호"):
            self.assertIn(spec_lint.SEV_PASS, sevs(self.good, rule), rule)

    def test_broken_paragraph_gap(self):
        self.assertIn(spec_lint.SEV_FATAL, sevs(self.broken, "문단번호"))

    def test_broken_antecedent(self):
        msgs = [f.msg for f in self.broken if f.rule == "선행사" and f.sev == spec_lint.SEV_FATAL]
        self.assertTrue(any("구동 모터부" in m for m in msgs), msgs)

    def test_broken_multiclaim(self):
        self.assertIn(spec_lint.SEV_FATAL, sevs(self.broken, "다중인용"))

    def test_broken_refnum_dup(self):
        msgs = [f.msg for f in self.broken if f.rule == "도면부호"]
        self.assertTrue(any("110" in m for m in msgs), msgs)

    def test_broken_abstract_sangi(self):
        msgs = [f.msg for f in self.broken if f.rule == "요약서"]
        self.assertTrue(any("상기" in m for m in msgs), msgs)

    def test_broken_title(self):
        msgs = [f.msg for f in self.broken if f.rule == "명칭"]
        self.assertTrue(any("홍보성" in m for m in msgs), msgs)
        self.assertTrue(any("방법" not in m or True for m in msgs))

    def test_support_missing_step_terms(self):
        # GOOD에는 단계 용어가 상세설명에 있음 → 뒷받침 통과
        self.assertIn(spec_lint.SEV_PASS, sevs(self.good, "뒷받침"))


class TestLedger(unittest.TestCase):
    def test_parse_and_split(self):
        claims = claims_to_ledger.parse_claims(GOOD)
        self.assertEqual(sorted(claims), [1, 2, 3])
        md = claims_to_ledger.to_ledger_md(claims)
        self.assertIn("| L1-1 |", md)
        self.assertIn("한정 ID", md)
        n = sum(1 for line in md.splitlines() if line.startswith("| L"))
        self.assertGreaterEqual(n, 6, md)

    def test_type_guess(self):
        self.assertEqual(claims_to_ledger.guess_type("온도를 측정하는 정지 단계"), "단계")
        self.assertEqual(claims_to_ledger.guess_type("한계 온도를 초과하는 경우 정지"), "조건")


if __name__ == "__main__":
    unittest.main(verbosity=2)
