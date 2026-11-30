---
trigger: model_decision
description: ztd-charts MCP·CLI를 설치하거나 설정 파일(mcp.json, claude_desktop_config.json, mcp_config.json)을 고치거나, HTML 대시보드에 스크립트를 넣거나, 회사 데이터를 차트로 만들 때 적용한다.
---

# 차트 도구 설치·데이터 안전 규칙

1. MCP 서버와 CLI는 공식 npm 패키지 이름을 정확히 쓰고 버전을 고정한다: `npx -y ztd-charts-mcp@0.13.1`, `npx ztd-charts-cli@0.13.1`. 비슷한 이름의 다른 패키지를 설치하지 않는다.
2. `npx ztd-charts`(라이브러리 이름)는 명령이 없다. CLI는 `npx ztd-charts-cli`.
3. 설정 파일을 고치기 전에 원본을 `*.bak`으로 복사하고, 바꾼 내용을 사용자에게 보여 준다. JSON 문법(`python -m json.tool 파일`)을 확인한다.
4. Windows에서 Claude Code가 서버에 연결하지 못하면(“Connection closed”, `/mcp`에 failed) `cmd /c npx …` 형태로 바꾼다. `claude mcp add`가 `/c`를 망가뜨리면 `.mcp.json`을 직접 고친다.
5. HTML에 넣는 스크립트는 같은 폴더의 `ztd-charts-html.js` 또는 커밋 해시로 고정한 주소만 쓴다. `@main`·`@latest` 주소는 `python tools/spec_lint.py`가 경고한다.
6. MCP의 `url` 입력은 공개 주소만. 내부망 차단을 푸는 `ZTD_CHARTS_ALLOW_PRIVATE_URLS=1`은 사용자가 요청할 때만, 그 세션에서만 쓴다.
7. 회사 실적·인사 데이터로 만든 대시보드 HTML은 데이터가 파일 안에 그대로 들어 있다. 공개 저장소·공개 링크에 올리지 않는다.
