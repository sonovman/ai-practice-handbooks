# patent-practice-orchestra 패키지 (핸드북 53)

상위 업무(patent-matter-orchestra) · 심판 전문(tribunal-rebuttal) · 조사·대응표(patent-orchestra) · 실행(Orca·수동)을 **작업 계약 · 공통 사건 데이터 · 의미 기반 승인**으로 잇는 최소 구현입니다. Python 3.9 이상, 표준 라이브러리만.

```
python tools/test_tools.py                 # 시험
python tools/run_demo.py --out dist/sample  # 합성 사건 세 시나리오 시범
python tools/build_upload.py               # 웹 앱용 스킬 묶음
python tools/deid_scan.py .                # 배포 전 비식별화 점검
```
실제 사건은 이 폴더 밖 독립 폴더에 만듭니다(풀기만 해서는 생기지 않습니다):
```
python tools/new_matter.py D:\Work\ip-cases\M-2027-001 --matter-id M-2027-001 --public-root D:\Work\ip-public
```
그 폴더에서 Claude Code·Codex·Antigravity(또는 Orca)를 열고 prompts/02부터 차례로. 단계표는 prompts/ 파일 이름 순서입니다.
모든 예시(DEMO-*)는 합성 데이터입니다.
