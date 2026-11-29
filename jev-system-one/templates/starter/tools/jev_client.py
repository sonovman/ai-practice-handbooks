#!/usr/bin/env python3
"""jev_client.py — TypeSafe Jev(System One) 최소 클라이언트 (표준 라이브러리만)

공식 SDK(typesafe-sdk) 없이도 HTTP 한 번으로 Jev를 부를 수 있게 만든 작은 도구입니다.
- 키: 환경변수 TYPESAFE_API_KEY, 없으면 현재 폴더의 .env 에서 읽습니다(키는 화면에 출력하지 않음).
- 429(한도 초과)·529(과부하)는 지수 백오프로 재시도합니다.
- --mock: 키 없이 연습하는 '모의 응답'(실제 Jev 아님). 같은 입력이면 늘 같은 값을 돌려줍니다.

사용 예:
  python tools/jev_client.py --spec specs/hello.json --state "배송이 5일째 안 와요. 내일까지 안 오면 환불해 주세요."
  python tools/jev_client.py --spec specs/hello.json --state "..." --dry-run     # 보낼 JSON만 확인
  python tools/jev_client.py --spec specs/hello.json --state "..." --mock        # 키 없이 모의 응답
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API_URL = "https://api.typesafe.ai/v1/systemone"
DEFAULT_MODEL = "jev-latest"
PRICE_PER_MTOK = 0.042  # 입력 100만 토큰당 달러(2026. 11. 29. 공식 Models 페이지). 출력은 현재 무료.


def load_key(env_path=".env"):
    key = os.environ.get("TYPESAFE_API_KEY", "").strip()
    if key:
        return key
    if os.path.isfile(env_path):
        with open(env_path, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"\s*TYPESAFE_API_KEY\s*=\s*(.+?)\s*$", line)
                if m:
                    return m.group(1).strip().strip("'\"")
    return ""


def build_payload(state, questions, model=DEFAULT_MODEL):
    if not questions:
        raise ValueError("질문(questions)이 하나 이상 필요합니다")
    return {"model": model, "state": state, "questions": questions}


def est_tokens(obj):
    """요금 어림용 거친 토큰 추정(영문 약 4자, 한글 약 1.5자 = 1토큰). 실제 청구는 응답의 usage.input_tokens."""
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    a = sum(1 for c in text if ord(c) < 128)
    return round(a / 4 + (len(text) - a) / 1.5)


def est_cost(tokens):
    return tokens / 1_000_000 * PRICE_PER_MTOK


# ---------- 모의(mock) 응답: 실제 Jev가 아니라 연습·시험용 ----------

def _seed(*parts):
    h = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def _overlap(text, words):
    t = text.lower()
    toks = [w for w in re.findall(r"[0-9a-z]+|[가-힣]+", words.lower()) if len(w) > 1]
    if not toks:
        return 0.0
    hits = sum(1 for w in toks if w in t)
    return min(1.0, hits / min(3, len(toks)))


def mock_answer(state, qid, q):
    """키워드 겹침 + 해시 잡음으로 만든 그럴듯한 값. 판단 품질은 의미 없음."""
    if isinstance(state, dict):
        text = " ".join(str(v) for v in state.values())
    elif isinstance(state, list):
        text = " ".join(str(v) for v in state)
    else:
        text = str(state)
    typ = q.get("type")
    if typ == "noul":
        hint = q.get("hint") or (q.get("criteria") or {}).get("true") or q.get("instructions", "")
        base = _overlap(text, hint)
        p = min(0.99, max(0.01, 0.08 + 0.9 * base + 0.06 * (_seed(text, qid) - 0.5)))
        return {"type": "noul", "noul": round(p, 3)}
    if typ == "choice":
        crit = q["criteria"]
        raw = {k: 0.05 + _overlap(text, k + " " + (v or "")) + 0.05 * _seed(text, qid, k) for k, v in crit.items()}
        tot = sum(raw.values())
        probs = {k: v / tot for k, v in raw.items()}
        top = max(probs, key=probs.get)
        n = len(probs)
        conf = (probs[top] - 1 / n) / (1 - 1 / n) if n > 1 else 1.0
        return {"type": "choice", "choice": top, "confidence": round(conf, 3),
                "probabilities": {k: round(v, 3) for k, v in probs.items()}}
    if typ == "score":
        levels = q["criteria"]
        raw = [0.05 + _overlap(text, lv) + 0.05 * _seed(text, qid, str(i)) for i, lv in enumerate(levels)]
        tot = sum(raw)
        probs = [v / tot for v in raw]
        score = sum(i * p for i, p in enumerate(probs))
        top = max(range(len(probs)), key=lambda i: probs[i])
        n = len(probs)
        conf = (probs[top] - 1 / n) / (1 - 1 / n) if n > 1 else 1.0
        return {"type": "score", "score": round(score, 3), "confidence": round(conf, 3),
                "legend": {str(i): lv for i, lv in enumerate(levels)},
                "probabilities": {str(i): round(p, 3) for i, p in enumerate(probs)}}
    raise ValueError(f"모의 모드가 지원하지 않는 질문 타입: {typ}")


def mock_call(payload):
    answers = {qid: mock_answer(payload["state"], qid, q) for qid, q in payload["questions"].items()}
    return {"model": "mock(실제 Jev 아님)", "answers": answers,
            "usage": {"input_tokens": est_tokens(payload), "output_tokens": 0}}


# ---------- 실제 호출 ----------

def strip_local_keys(questions):
    """키트 전용 필드(hint 등)는 API로 보내지 않는다."""
    out = {}
    for qid, q in questions.items():
        out[qid] = {k: v for k, v in q.items() if k in ("type", "instructions", "criteria")}
    return out


def call(payload, key, retries=4, timeout=30, opener=urllib.request.urlopen, sleep=time.sleep):
    if not key:
        raise RuntimeError("TYPESAFE_API_KEY가 없습니다. .env 또는 환경변수에 넣거나 --mock 으로 연습하세요.")
    body = dict(payload, questions=strip_local_keys(payload["questions"]))
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    delay = 1.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(API_URL, data=data, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with opener(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 529) and attempt < retries:
                ra = e.headers.get("retry-after") if e.headers else None
                sleep(float(ra) if ra and ra.replace(".", "", 1).isdigit() else delay)
                delay *= 2
                continue
            msg = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
            hint = {401: "API 키가 없거나 틀렸습니다", 422: "질문 형식 오류(응답 본문에 필드명)",
                    400: "요청 규칙 위반 또는 길이 초과(max_tokens_exceeded)"}.get(e.code, "")
            raise RuntimeError(f"HTTP {e.code} {hint} {msg}".strip())
    raise RuntimeError("재시도 한도 초과")


def run(state, questions, model=DEFAULT_MODEL, mock=False, key=None, **kw):
    payload = build_payload(state, questions, model)
    if mock:
        return mock_call(payload)
    return call(payload, key if key is not None else load_key(), **kw)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Jev(System One) 한 번 호출")
    ap.add_argument("--spec", required=True, help="질문 JSON 파일(questions 객체)")
    ap.add_argument("--state", required=True, help="판단할 글(또는 @파일경로)")
    ap.add_argument("--model", default=os.environ.get("TYPESAFE_DEFAULT_MODEL", DEFAULT_MODEL))
    ap.add_argument("--mock", action="store_true", help="키 없이 모의 응답(실제 Jev 아님)")
    ap.add_argument("--dry-run", action="store_true", help="보낼 JSON과 예상 비용만 출력")
    a = ap.parse_args(argv)
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    questions = spec.get("questions", spec)
    state = a.state
    if state.startswith("@"):
        with open(state[1:], encoding="utf-8") as f:
            state = f.read()
    payload = build_payload(state, questions, a.model)
    if a.dry_run:
        body = dict(payload, questions=strip_local_keys(questions))
        print(json.dumps(body, ensure_ascii=False, indent=2))
        t = est_tokens(body)
        print(f"\n# 입력 토큰 추정 약 {t:,} → 약 ${est_cost(t):.6f} (1회)")
        return 0
    try:
        res = run(state, questions, a.model, mock=a.mock)
    except RuntimeError as e:
        print("오류: " + str(e))
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
