---
trigger: model_decision
description: 발명신고서·특허명세서·청구항 작성이나 검토 요청이 나오면 적용한다.
---

# 명세서 작성 요청 감지 시 규칙

1. 발명신고서/명세서/청구항 관련 요청이면 `.agents/skills/patent-spec-drafter/SKILL.md`의
   6단계 절차를 따른다. 서식 순서가 아니라 **청구항 먼저** 설계한다.
2. 새 발명이면 Phase 1 인터뷰부터 시작하고, 기존 초안이 오면 먼저
   `python tools/spec_lint.py`로 검칙한 뒤 결과를 바탕으로 어느 Phase부터 보완할지 제안한다.
3. 청구항을 만들거나 고칠 때마다 한정 원장을 갱신한다
   (`python tools/claims_to_ledger.py`로 골격 생성 가능).
4. 선행문헌 번호·서지사항은 사용자가 제공하거나 웹에서 확인한 것만 기재한다.
5. 산출물은 전부 `work/`에 저장하고, 변리사 검토 쟁점 목록을 함께 갱신한다.
