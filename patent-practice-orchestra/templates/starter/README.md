# patent-practice-orchestra 패키지 (핸드북 53)

상위 업무(patent-matter-orchestra) · 심판 전문(tribunal-rebuttal) · 조사·대응표(patent-orchestra) · 실행(Orca·수동)을 **작업지시서 · 공통 사건 데이터 · 의미 기반 승인**으로 잇는 최소 구현입니다. Python 3.9 이상, 표준 라이브러리만.

```
python tools/test_tools.py                 # 시험
python kits/claim-construction/tools/test_construe_check.py   # 31편 키트 시험(test_apply_to_ledger.py도)
python kits/design-around/tools/test_design_around_eval.py    # 32편 키트 시험
python tools/run_demo.py --out dist/sample  # 합성 사건 시범(0·A·B·C·E)
python tools/build_upload.py               # 웹 앱용 스킬 묶음
python tools/deid_scan.py .                # 배포 전 비식별화 점검
```
실제 사건은 이 폴더 밖 독립 폴더에 만듭니다(풀기만 해서는 생기지 않습니다):
```
python tools/new_matter.py D:\Work\ip-cases\M-2027-001 --matter-id M-2027-001 --public-root D:\Work\ip-public
```
그 폴더에서 Claude Code·Codex·Antigravity(또는 Orca)를 열고 prompts/02부터 차례로. 단계표는 prompts/ 파일 이름 순서입니다.
기술 이해·쟁점 분석 중 해석이 결론을 가를 것 같으면 코디네이터가 먼저 묻고(prompts/15), '필요' 답이 있을 때만
31편 청구범위 해석(prompts/16)·32편 회피설계 판단 절차로 발명의 본질 분석(prompts/17)을 진행합니다. 키트 원본은 kits/.
모든 예시(DEMO-*)는 합성 데이터입니다.
