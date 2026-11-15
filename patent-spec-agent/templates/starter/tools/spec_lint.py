#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec_lint.py — 한국 특허명세서 초안 기재불비 검칙기 (표준 라이브러리만 사용)

사용법:
    python tools/spec_lint.py work/명세서초안.md
    python tools/spec_lint.py work/명세서초안.md -o work/검증보고서.md

검칙 항목:
  1. 식별항목 존재·순서 (별지 제15호 서식 기준)
  2. 문단번호 【0001】 연속성
  3. 청구항 선행사('상기') 누락
  4. 다중인용 종속항의 다중인용항 재인용 (특허법 시행령 제5조)
  5. 청구항 구성요소의 상세한 설명 뒷받침
  6. 도면부호 일관성 (1부호 1명칭, 부호의 설명 대조)
  7. 요약서 '상기' 금지·분량
  8. 발명의 명칭과 청구항 결어부 범주 일치

결과는 '치명적 결함 / 보완 권고 / 확인 필요 / 통과'로 나누어 보고한다.
이 도구는 형식 검칙 보조 수단일 뿐이며, 법적 판단과 최종 확인은
반드시 변리사 검토를 거쳐야 한다.
"""
import argparse
import re
import sys
import unicodedata

SEV_FATAL = "치명적 결함"
SEV_WARN = "보완 권고"
SEV_CHECK = "확인 필요"
SEV_PASS = "통과"

# 별지 제15호 서식의 식별항목 순서(주요 항목)
SECTION_ORDER = [
    "발명의 명칭",
    "기술분야",
    "발명의 배경이 되는 기술",
    "해결하려는 과제",
    "과제의 해결 수단",
    "발명의 효과",
    "도면의 간단한 설명",
    "발명을 실시하기 위한 구체적인 내용",
    "청구범위",
    "요약서",
]
REQUIRED_SECTIONS = set(SECTION_ORDER) - {"도면의 간단한 설명"}

# 구성요소 후보를 찾는 접미어(필요하면 자유롭게 추가)
COMPONENT_SUFFIX = (
    "부|모듈|유닛|부재|장치|시스템|센서|밸브|펌프|수단|기구|프레임|하우징|챔버|노즐|"
    "기판|층|판|축|롤러|기어|스위치|컨트롤러|제어기|단계|공정|용기|날부|히터|전극|배관|팬"
)
CATEGORY_WORDS = ["장치", "방법", "시스템", "조성물", "프로그램", "기록매체", "매체", "구조물", "조립체", "키트"]


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s)


class Finding:
    def __init__(self, sev, rule, msg):
        self.sev, self.rule, self.msg = sev, rule, msg


class Spec:
    """식별항목(【…】) 기반 명세서 파서"""

    def __init__(self, text: str):
        self.text = _norm(text)
        self.sections = {}      # 이름 -> (시작위치, 본문)
        self.order = []         # 등장 순서의 식별항목 이름
        self._parse()

    def _parse(self):
        pat = re.compile(r"^【([^】\d][^】]*)】", re.M)
        marks = [(m.start(), m.group(1).strip()) for m in pat.finditer(self.text)]
        for i, (pos, name) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else len(self.text)
            body = self.text[pos:end]
            name = re.sub(r"\s+", " ", name)
            # 같은 이름이 여러 번 나오면 처음 것만 대표로
            if name not in self.sections:
                self.sections[name] = (pos, body)
            self.order.append((pos, name))

    def body(self, *names) -> str:
        for n in names:
            for key, (pos, body) in self.sections.items():
                if key.startswith(n) or n in key:
                    return body
        return ""

    def pos(self, *names):
        for n in names:
            for key, (pos, body) in self.sections.items():
                if key.startswith(n) or n in key:
                    return pos
        return None


def parse_claims(spec: Spec):
    """【청구항 N】 단위로 분해. 반환: {번호: 본문}"""
    claims = {}
    m = re.search(r"【(?:특허)?청구범위】", spec.text)
    if not m:
        return claims
    zone = spec.text[m.start():]
    end_m = re.search(r"【요약서?】", zone)
    if end_m:
        zone = zone[: end_m.start()]
    pat = re.compile(r"【청구항\s*(\d+)】")
    marks = [(m.start(), int(m.group(1))) for m in pat.finditer(zone)]
    for i, (pos, no) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(zone)
        claims[no] = re.sub(r"【청구항\s*\d+】", "", zone[pos:end]).strip()
    return claims


def claim_parents(body: str):
    """인용하는 항 번호 목록. '제1항 또는 제2항에 있어서', '청구항 1에 있어서',
    '제1항 내지 제3항 중 어느 한 항에 있어서' 지원."""
    head = body.split("에 있어서", 1)[0] if "에 있어서" in body else ""
    nums = [int(n) for n in re.findall(r"(?:제|청구항)\s*(\d+)\s*항?", head)]
    # '내지' 범위 전개
    m = re.search(r"(?:제|청구항)\s*(\d+)\s*항?\s*내지\s*(?:제|청구항)?\s*(\d+)", head)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        nums = list(range(a, b + 1))
    return sorted(set(nums))


def check_sections(spec: Spec):
    out = []
    found_names = list(spec.sections.keys())

    def find_like(target):
        for k in found_names:
            if target in k:
                return k
        return None

    positions = []
    for name in SECTION_ORDER:
        k = find_like(name)
        if k is None:
            if name in REQUIRED_SECTIONS:
                out.append(Finding(SEV_FATAL, "식별항목", f"【{name}】 항목이 없습니다."))
            else:
                out.append(Finding(SEV_CHECK, "식별항목", f"【{name}】 항목이 없습니다. 도면이 있는 발명이면 추가하세요."))
        else:
            positions.append((spec.sections[k][0], name))
    mis = [n for (p, n), (p2, n2) in zip(positions, sorted(positions)) if n != n2]
    if mis:
        out.append(Finding(SEV_WARN, "식별항목", "식별항목 순서가 서식 순서와 다릅니다: " + ", ".join(sorted(set(mis)))))
    if not mis and not any(f.sev == SEV_FATAL and f.rule == "식별항목" for f in out):
        out.append(Finding(SEV_PASS, "식별항목", "주요 식별항목이 서식 순서대로 존재합니다."))
    return out


def check_paragraph_numbers(spec: Spec):
    out = []
    nums = [int(m.group(1)) for m in re.finditer(r"【(\d{4})】", spec.text)]
    if not nums:
        return [Finding(SEV_WARN, "문단번호", "4자리 문단번호(【0001】…)가 없습니다. 출원 서식 변환 전에 부여하세요.")]
    bad = [f"{a:04d}→{b:04d}" for a, b in zip(nums, nums[1:]) if b != a + 1]
    if nums[0] != 1:
        out.append(Finding(SEV_WARN, "문단번호", f"문단번호가 【{nums[0]:04d}】부터 시작합니다. 【0001】부터 시작하세요."))
    if bad:
        out.append(Finding(SEV_FATAL, "문단번호", "문단번호가 건너뛰거나 역행합니다: " + ", ".join(bad[:10])))
    if not out:
        out.append(Finding(SEV_PASS, "문단번호", f"문단번호 {len(nums)}개가 【0001】부터 연속합니다."))
    return out


_WORD = r"[가-힣A-Za-z0-9]+"


_JOSA = r"(은|는|이|가|을|를|과|와|의|도|만|에서|에게|으로|로|에)$"


def _introduced(text_before: str, phrase_words):
    """phrase_words(리스트)가 앞선 텍스트에 등장했는지: 2어절→1어절 순으로,
    마지막 어절의 조사를 떼어 보면서 확인"""
    t = text_before.replace(" ", "")
    for k in (2, 1):
        if len(phrase_words) < k:
            continue
        cand = "".join(phrase_words[:k])
        for c in (cand, re.sub(_JOSA, "", cand)):
            if len(c) >= 2 and c in t:
                return True
    return False


def check_antecedent(spec: Spec, claims):
    out = []
    problems = []
    for no in sorted(claims):
        # 인용 사슬의 텍스트(조상 항 포함)를 선행 문맥으로 사용
        chain = ""
        stack = list(claim_parents(claims[no]))
        seen = set()
        while stack:
            p = stack.pop()
            if p in seen or p not in claims:
                continue
            seen.add(p)
            chain += claims[p]
            stack.extend(claim_parents(claims[p]))
        body = claims[no]
        for m in re.finditer(r"상기\s+((?:%s\s*){1,3})" % _WORD, body):
            words = m.group(1).split()
            before = chain + body[: m.start()]
            if not _introduced(before, words):
                problems.append(f"청구항 {no}: '상기 {' '.join(words[:2])}' 의 선행 기재를 찾지 못했습니다.")
    if problems:
        for p in problems:
            out.append(Finding(SEV_FATAL, "선행사", p + " (특허법 제42조 제4항 제2호 명확성)"))
    elif claims:
        out.append(Finding(SEV_PASS, "선행사", "청구항의 '상기' 용어에 선행 기재가 모두 존재합니다."))
    return out


def check_multiclaim(spec: Spec, claims):
    out = []
    multi = {no for no, b in claims.items() if len(claim_parents(b)) >= 2}
    bad = []
    for no, b in claims.items():
        for p in claim_parents(b):
            if p in multi and len(claim_parents(b)) >= 2:
                bad.append(f"청구항 {no}이(가) 다중인용항인 청구항 {p}을(를) 다시 다중인용합니다.")
    for msg in bad:
        out.append(Finding(SEV_FATAL, "다중인용", msg + " (특허법 시행령 제5조)"))
    if claims and not bad:
        out.append(Finding(SEV_PASS, "다중인용", "다중인용 종속항의 재인용 오류가 없습니다."))
    return out


_STOPWORDS = {"상기", "및", "또는", "위한", "것을", "특징으로", "포함하는", "구비하는", "이루어지는"}


def claim_components(claims):
    """청구항에서 구성요소 후보 용어 추출.
    세미콜론/마침표로 나눈 각 한정의 끝에 오는 명사구(구성요소 명칭)를 취한다."""
    comps = set()
    for b in claims.values():
        for part in re.split(r"[;.]", b):
            m = re.search(r"((?:%s\s+){0,2}%s)\s*$" % (_WORD, _WORD), part.strip())
            if not m:
                continue
            cand = [w for w in m.group(1).split() if w not in _STOPWORDS]
            if not cand:
                continue
            # 머리 명사(마지막 어절)에서 거꾸로, 조사·관형형으로 끝나지 않는 어절만 붙인다
            words = [cand[-1]]
            for w in reversed(cand[:-1]):
                if re.search(r"(는|된|한|할|될|의|를|을|이|가|은|와|과|로|여|며|고)$", w):
                    break
                words.insert(0, w)
            term = " ".join(words)
            if re.search(r"(?:%s)$" % COMPONENT_SUFFIX, words[-1]) and 2 <= len(term.replace(" ", "")) <= 20:
                comps.add(term)
    return comps


def check_support(spec: Spec, claims):
    out = []
    detail = spec.body("발명을 실시하기 위한 구체적인 내용")
    if not detail:
        return [Finding(SEV_FATAL, "뒷받침", "【발명을 실시하기 위한 구체적인 내용】이 없습니다.")]
    miss = []
    d = detail.replace(" ", "")
    for term in sorted(claim_components(claims)):
        if term.replace(" ", "") not in d:
            miss.append(term)
    if miss:
        for t in miss:
            out.append(Finding(SEV_WARN, "뒷받침", f"청구항 용어 '{t}' 가 상세한 설명에 보이지 않습니다. 대응 문단을 추가하세요. (제42조 제4항 제1호)"))
    else:
        out.append(Finding(SEV_PASS, "뒷받침", "청구항 구성요소 용어가 상세한 설명에 모두 등장합니다."))
    return out


def check_ref_numbers(spec: Spec):
    out = []
    detail = spec.body("발명을 실시하기 위한 구체적인 내용") + spec.body("도면의 간단한 설명")
    pairs = {}
    for m in re.finditer(r"((?:%s\s*){1,3})\((\d{1,4})\)" % _WORD, detail):
        toks = m.group(1).split()
        while toks and (
            toks[0] in ("상기", "본", "그", "및", "또는")
            or re.search(_JOSA, toks[0])
            or re.search(r"(하면|하여|되어|되며|따른|도)$", toks[0])
        ):
            toks.pop(0)
        if not toks:
            continue
        pairs.setdefault(m.group(2), set()).add("".join(toks[-2:]))
    dup = {num: names for num, names in pairs.items() if len(names) > 1}
    for num, names in sorted(dup.items()):
        out.append(Finding(SEV_WARN, "도면부호", f"부호 ({num}) 가 여러 명칭에 쓰였습니다: {', '.join(sorted(names))}"))
    legend = spec.body("부호의 설명")
    if legend:
        legend_nums = set(re.findall(r"(\d{1,4})\s*[:：]", legend))
        body_nums = set(pairs)
        only_body = body_nums - legend_nums
        only_legend = legend_nums - body_nums
        if only_body:
            out.append(Finding(SEV_WARN, "도면부호", "본문에만 있고 부호의 설명에 없는 부호: " + ", ".join(sorted(only_body))))
        if only_legend:
            out.append(Finding(SEV_WARN, "도면부호", "부호의 설명에만 있고 본문에 없는 부호: " + ", ".join(sorted(only_legend))))
    if not out:
        out.append(Finding(SEV_PASS, "도면부호", "도면부호가 1부호 1명칭으로 일관됩니다."))
    return out


def check_abstract(spec: Spec):
    out = []
    m = re.search(r"【요약서?】", spec.text)
    if not m:
        return [Finding(SEV_FATAL, "요약서", "【요약서】가 없습니다.")]
    ab = spec.text[m.start():]
    body = re.sub(r"【[^】]*】", "", ab)
    if "상기" in body:
        out.append(Finding(SEV_WARN, "요약서", "요약서에 '상기'가 있습니다. 일반 문장체로 바꾸세요."))
    plain = re.sub(r"\s", "", body)
    if len(plain) > 700:
        out.append(Finding(SEV_WARN, "요약서", f"요약서가 깁니다({len(plain)}자). 핵심만 간결하게 줄이세요."))
    if "대표도" not in spec.text:
        out.append(Finding(SEV_CHECK, "요약서", "【대표도】 지정이 없습니다. 도면이 있으면 지정하세요."))
    if not out:
        out.append(Finding(SEV_PASS, "요약서", "요약서가 일반 문장체이고 분량이 적절합니다."))
    return out


def check_title(spec: Spec, claims):
    out = []
    title = re.sub(r"\{[^}]*\}", "", spec.body("발명의 명칭"))
    title = re.sub(r"【[^】]*】", "", title).strip()
    if not title:
        return [Finding(SEV_FATAL, "명칭", "【발명의 명칭】이 비어 있습니다.")]
    for w in ("최신", "우수", "효과적", "획기적", "최고"):
        if w in title:
            out.append(Finding(SEV_WARN, "명칭", f"명칭에 홍보성 표현 '{w}' 이(가) 있습니다. 제거하세요."))
    cats_claim = set()
    for b in claims.values():
        tail = re.sub(r"\s", "", b)[-40:]
        for c in CATEGORY_WORDS:
            if c in tail:
                cats_claim.add(c)
                break
    missing = [c for c in cats_claim if c not in title.replace(" ", "")]
    if missing:
        out.append(Finding(SEV_WARN, "명칭", f"청구항 결어부 범주 {missing} 가 명칭에 없습니다. 명칭과 결어부를 일치시키세요."))
    if not out:
        out.append(Finding(SEV_PASS, "명칭", "명칭에 금지 표현이 없고 청구항 범주와 일치합니다."))
    return out


def run_all(text: str):
    spec = Spec(text)
    claims = parse_claims(spec)
    findings = []
    findings += check_sections(spec)
    findings += check_paragraph_numbers(spec)
    if not claims:
        findings.append(Finding(SEV_FATAL, "청구항", "【청구항 N】을 찾지 못했습니다."))
    findings += check_antecedent(spec, claims)
    findings += check_multiclaim(spec, claims)
    findings += check_support(spec, claims)
    findings += check_ref_numbers(spec)
    findings += check_abstract(spec)
    findings += check_title(spec, claims)
    return findings


def to_markdown(findings, src_name):
    order = [SEV_FATAL, SEV_WARN, SEV_CHECK, SEV_PASS]
    icon = {SEV_FATAL: "✖", SEV_WARN: "▲", SEV_CHECK: "？", SEV_PASS: "○"}
    lines = [f"# 기재불비 검칙 보고서 — {src_name}", ""]
    n_fatal = sum(1 for f in findings if f.sev == SEV_FATAL)
    n_warn = sum(1 for f in findings if f.sev == SEV_WARN)
    lines.append(f"- 치명적 결함 {n_fatal}건 · 보완 권고 {n_warn}건")
    lines.append("- 이 보고서는 형식 검칙 결과이며, 최종 판단은 변리사 검토가 필요합니다.")
    lines.append("")
    for sev in order:
        group = [f for f in findings if f.sev == sev]
        if not group:
            continue
        lines.append(f"## {icon[sev]} {sev} ({len(group)})")
        for f in group:
            lines.append(f"- [{f.rule}] {f.msg}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="한국 특허명세서 초안 기재불비 검칙기")
    ap.add_argument("file", help="명세서 초안 파일(md/txt, 【식별항목】 형식)")
    ap.add_argument("-o", "--output", help="보고서 저장 경로(md)")
    args = ap.parse_args(argv)
    with open(args.file, encoding="utf-8") as fh:
        text = fh.read()
    findings = run_all(text)
    report = to_markdown(findings, args.file)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(report)
        print(f"보고서 저장: {args.output}")
    else:
        print(report)
    return 1 if any(f.sev == SEV_FATAL for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
