---
trigger: model_decision
description: Gemini Notebook(NotebookLM)에 소스를 올리거나, 사내 문서·발명 자료·특허 대리인 의견을 다루거나, 노트북 공유·외부 전송을 할 때 적용한다.
---

# 비밀 자료 보호 규칙

1. 소스를 등록하기 전 `python tools/source_gate.py <목록> --plan work/plan.json --report work/gate-report.md` 를 실행하고, 점검표의 [실패]가 0인지 사용자에게 보여 준다.
2. 비밀 표지(대외비·영업비밀·미공개·출원 전·CONFIDENTIAL·privileged 등)가 잡히면 내용을 고쳐서 우회하지 말고 그 항목을 빼고 보고한다. 표지를 지워 통과시키는 일은 하지 않는다.
3. PDF·HWP·이미지처럼 도구가 본문을 읽지 못하는 파일은 "사람 확인 필요"로 표시하고, 사용자가 확인했다고 답한 뒤에만 올린다.
4. 회사 고유 프로젝트명·코드명은 `examples/keywords-example.txt` 를 본떠 목록으로 만들고 `--keywords` 로 넘긴다.
5. 노트북 공유 링크를 만들거나 외부로 보내는 일은 하지 않는다. 필요하면 사용자에게 화면에서 직접 하도록 안내한다.
6. Workspace(회사) 계정 노트북의 자료를 개인 계정 노트북으로 옮기지 않는다.
