#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""api_request.py — OpenAI Responses API 요청을 안전하게 만들고(기본: 미리보기) 필요할 때만 보내는 도구

앱에 API를 붙이기 전에 '무엇이 어디로 나가는지'를 눈으로 확인하려고 만들었다. 표준 라이브러리만 쓴다.
  - API 키는 코드·설정 파일이 아니라 환경 변수 OPENAI_API_KEY 에서만 읽는다(화면에는 앞 3자만).
  - 출력 길이 제한은 Responses API의 max_output_tokens 를 쓴다
    (Chat Completions의 옛 max_tokens 를 최신 추론 모델에 보내면 'Unsupported parameter' 오류가 난다).
  - 보내기 전에 대응표(pseudonym.py)의 실명이 프롬프트에 남아 있으면 멈춘다.
  - 모델 이름은 자주 바뀌므로 --model 이나 OPENAI_MODEL 로 주고, 공식 모델 목록에서 고른다.

예)
  python tools/api_request.py --system examples/system-prompt.md --input "학생03: 발표, 친구 도움" --map work/name-map.json
  python tools/api_request.py ... --send          (실제 호출, 과금됨)
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://api.openai.com/v1/responses"


def build_payload(model, system, user_input, max_output_tokens=None, effort=None):
    if not model:
        raise ValueError("모델 이름이 없습니다: --model 또는 환경 변수 OPENAI_MODEL")
    p = {"model": model, "instructions": system, "input": user_input}
    if max_output_tokens:
        if max_output_tokens < 256:
            raise ValueError("max_output_tokens가 너무 작습니다(256 미만). 추론 모델은 생각하는 데도 토큰을 써서 빈 응답이 나올 수 있습니다")
        p["max_output_tokens"] = int(max_output_tokens)
    if effort:
        p["reasoning"] = {"effort": effort}
    return p


def check_names(text, map_path):
    if not map_path or not os.path.isfile(map_path):
        return []
    with open(map_path, "r", encoding="utf-8") as f:
        m = json.load(f)
    return sorted(r for r in m.get("real_to_alias", {}) if r and r in text)


def extract_text(resp):
    """Responses API 응답에서 글만 뽑는다(output_text 우선, 없으면 output[].content[].text)."""
    if isinstance(resp.get("output_text"), str):
        return resp["output_text"]
    parts = []
    for item in resp.get("output", []) or []:
        for c in item.get("content", []) or []:
            if c.get("type") in ("output_text", "text") and c.get("text"):
                parts.append(c["text"])
    return "".join(parts)


def send(payload, key, opener=urllib.request.urlopen, timeout=60):
    req = urllib.request.Request(
        ENDPOINT, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with opener(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        hint = ""
        if "Unsupported parameter" in body or "not permitted" in body:
            hint = "\n힌트: 이 모델이 받지 않는 매개변수가 있습니다. max_tokens·temperature 등을 빼거나 공식 문서의 이름으로 바꾸세요."
        if e.code == 401:
            hint = "\n힌트: API 키가 틀렸거나 폐기됨. platform.openai.com에서 새로 발급하세요."
        if e.code == 429:
            hint = "\n힌트: 크레딧 부족 또는 호출 한도 초과(Billing 확인)."
        raise RuntimeError(f"API 오류 {e.code}: {body[:500]}{hint}")


def main(argv=None, opener=urllib.request.urlopen):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="OpenAI Responses API 요청 미리보기·전송")
    ap.add_argument("--model", default=os.environ.get("OPENAI_MODEL"))
    ap.add_argument("--system", required=True, help="시스템 프롬프트 파일(.md)")
    ap.add_argument("--input", required=True, help="보낼 글(가명 처리된 것)")
    ap.add_argument("--max-output-tokens", type=int, default=1200)
    ap.add_argument("--effort", choices=["minimal", "low", "medium", "high"])
    ap.add_argument("--map", help="pseudonym.py 대응표 — 실명이 남았으면 멈춤")
    ap.add_argument("--send", action="store_true", help="실제 호출(과금)")
    a = ap.parse_args(argv)

    with open(a.system, "r", encoding="utf-8-sig") as f:
        system = f.read().strip()
    left = check_names(system + "\n" + a.input, a.map)
    if left:
        print(f"[중단] 실명이 프롬프트에 남아 있습니다: {left} — pseudonym.py text 로 먼저 가명 처리하세요", file=sys.stderr)
        return 2
    try:
        payload = build_payload(a.model, system, a.input, a.max_output_tokens, a.effort)
    except ValueError as e:
        print(f"[중단] {e}", file=sys.stderr)
        return 2
    key = os.environ.get("OPENAI_API_KEY", "")
    shown = (key[:3] + "…(가림)") if key else "(없음 — 환경 변수 OPENAI_API_KEY)"
    print(f"보낼 곳: {ENDPOINT}\n키: {shown}\n본문:")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if not a.send:
        print("\n(미리보기만 했습니다. 실제로 보내려면 --send)")
        return 0
    if not key:
        print("[중단] OPENAI_API_KEY가 없습니다", file=sys.stderr)
        return 2
    try:
        resp = send(payload, key, opener=opener)
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 2
    text = extract_text(resp)
    usage = resp.get("usage", {})
    print("\n--- 응답 ---\n" + (text or "(빈 응답 — max_output_tokens를 늘리거나 effort를 낮춰 보세요)"))
    if usage:
        print(f"\n토큰: 입력 {usage.get('input_tokens')} · 출력 {usage.get('output_tokens')}")
    return 0 if text else 1


if __name__ == "__main__":
    sys.exit(main())
