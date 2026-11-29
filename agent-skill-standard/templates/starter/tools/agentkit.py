#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""agentkit.py — 에이전트·스킬 관리 표준 도구 (Python 3 표준 라이브러리만 사용)

하위 명령
  lint        스킬 패키지 점검: Agent Skills 표준 머리말·폴더 구조·참조 파일·업로드 함정
  checkpoint  에이전트가 채운 '빈칸 체크포인트'를 원본 파일과 기계로 대조
  sync        원본 스킬 폴더 한 곳을 여러 도구 서랍에 연결(link) 또는 복사(copy) — 기본은 미리보기
  ledger      전문가 피드백 원장(딥트윈 라이트): add · show · promote(후보) · approve(사람 승인)
  log/health  작업 기록(JSONL) 한 줄 남기기 / 토큰·지연·반복 실패 점검

종료 코드: 0 정상 · 1 경고(정리 권장) · 2 실패
예)
  python tools/agentkit.py lint .agents/skills/agent-harness
  python tools/agentkit.py checkpoint work/checkpoint.md --root .
  python tools/agentkit.py sync --source ~/my-skills --target .claude/skills --target .agents/skills
  python tools/agentkit.py ledger add --twin memory/twin-obviousness --tag 현저한효과 --feedback "..."
  python tools/agentkit.py health work/run-log.jsonl --max-tokens 150000
"""
import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import sys

# ───────────────────────── 공통 ─────────────────────────
OK, WARN, FAIL = 0, 1, 2
LABEL = {OK: "정상", WARN: "경고", FAIL: "실패"}


class Report:
    def __init__(self):
        self.items = []  # (level, msg)

    def add(self, level, msg):
        self.items.append((level, msg))

    def ok(self, msg):
        self.add(OK, msg)

    def warn(self, msg):
        self.add(WARN, msg)

    def fail(self, msg):
        self.add(FAIL, msg)

    @property
    def code(self):
        return max([lv for lv, _ in self.items], default=OK)

    def text(self, title):
        lines = [f"# {title}", ""]
        for lv, msg in self.items:
            lines.append(f"- [{LABEL[lv]}] {msg}")
        n_f = sum(1 for lv, _ in self.items if lv == FAIL)
        n_w = sum(1 for lv, _ in self.items if lv == WARN)
        lines += ["", f"결과: {LABEL[self.code]} (실패 {n_f} · 경고 {n_w})"]
        return "\n".join(lines)


def _read(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return f.read()


def _norm(s):
    """공백·따옴표·줄바꿈 차이를 무시한 비교용 문자열."""
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return re.sub(r"\s+", "", s).strip("\"'「」『』")


def _today():
    return _dt.date.today().isoformat()


def _out(text, report_path=None):
    print(text)
    if report_path:
        d = os.path.dirname(os.path.abspath(report_path))
        os.makedirs(d, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(text + "\n")


# ───────────────────────── lint ─────────────────────────
STD_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# 표준은 아니지만 특정 제품이 읽는 필드(정보로만 안내)
PRODUCT_KEYS = {
    "disable-model-invocation", "user-invocable", "argument-hint", "paths", "model",
    "context", "agent", "hooks", "version", "when_to_use",
}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SITUATION_HINTS = ("때", "경우", "사용", "use when", "when ")
NAG_RE = re.compile(r"(꼼꼼히|철저히|절대로?|반드시|빠짐없이|명심)")
REF_RE = re.compile(r"(?<![\w/.-])((?:references|templates|assets|scripts|examples)/[\w./-]+\.[A-Za-z0-9]+)")
MDLINK_RE = re.compile(r"\]\(([^)#\s]+)\)")
JUNK = (".DS_Store", "Thumbs.db")


def parse_frontmatter(text):
    """아주 단순한 YAML 머리말 파서. (dict, body, error)를 돌려준다.
    최상위 'key: value', 블록(| >), 들여쓴 하위 줄(목록·맵)을 문자열로 모은다."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text, "SKILL.md 첫 줄이 '---'가 아님(머리말 없음)"
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, text, "머리말을 닫는 '---'가 없음"
    fm, cur = {}, None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[0] not in " \t" and ":" in raw:
            k, v = raw.split(":", 1)
            cur = k.strip()
            v = v.strip()
            fm[cur] = "" if v in ("|", ">", "|-", ">-") else v.strip("\"'")
        elif cur is not None:
            fm[cur] = (fm[cur] + " " + raw.strip()).strip()
    body = "\n".join(lines[end + 1:])
    return fm, body, None


def lint_skill(skill_dir, upload=False):
    r = Report()
    skill_dir = os.path.abspath(os.path.expanduser(skill_dir))
    if not os.path.isdir(skill_dir):
        r.fail(f"폴더가 없음: {skill_dir}")
        return r
    dirname = os.path.basename(skill_dir.rstrip(os.sep))
    md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(md):
        subs = [d for d in os.listdir(skill_dir)
                if os.path.isfile(os.path.join(skill_dir, d, "SKILL.md"))]
        if subs:
            r.fail(f"폴더가 한 겹 더 들어감: {dirname}/{subs[0]}/SKILL.md → SKILL.md를 {dirname}/ 바로 아래로")
        else:
            r.fail("SKILL.md가 없음 (파일 이름은 대문자 SKILL.md)")
        return r
    text = _read(md)
    fm, body, err = parse_frontmatter(text)
    if err:
        r.fail(err)
        return r

    # name
    name = fm.get("name", "")
    if not name:
        r.fail("name 없음 (필수)")
    else:
        if len(name) > 64 or not NAME_RE.match(name):
            r.fail(f"name '{name}' — 영문 소문자·숫자·하이픈만, 64자 이내, 하이픈으로 시작·끝·연속 금지")
        if name != dirname:
            r.fail(f"name '{name}'과 폴더 이름 '{dirname}'이 다름 (같아야 함)")
        if name and NAME_RE.match(name) and name == dirname:
            r.ok(f"name '{name}' 규칙·폴더 이름 일치")

    # description
    desc = fm.get("description", "")
    if not desc:
        r.fail("description 없음 (필수) — 무엇을 하고 언제 쓰는지")
    else:
        n = len(desc)
        if n > 1024:
            r.fail(f"description {n}자 — 표준 상한 1024자 초과")
        elif n > 200:
            r.warn(f"description {n}자 — claude.ai 업로드는 200자 이하만 받음. 첫 문장에 핵심을")
        else:
            r.ok(f"description {n}자")
        if not any(h in desc.lower() for h in SITUATION_HINTS):
            r.warn("description에 '언제 쓰는지'(…할 때 사용) 단서가 없음 — 엉뚱한 상황에 불리거나 안 불릴 수 있음")
        if n < 20:
            r.warn("description이 너무 짧음 — 대상·상황 키워드를 넣기")

    # 머리말 필드
    for k in fm:
        if k in STD_KEYS:
            continue
        if k in PRODUCT_KEYS:
            r.ok(f"'{k}' — 표준 밖 제품 전용 필드(그 제품에서만 동작)")
        else:
            r.warn(f"'{k}' — Agent Skills 표준에 없는 필드. 대부분의 도구가 무시함"
                   + (" → 호출 조건은 description 문장 안에" if k in ("triggers", "trigger", "keywords", "tags") else ""))

    # 본문
    body_lines = body.strip().splitlines()
    if not body_lines:
        r.fail("본문이 비어 있음 — 단계별 절차를 적기")
    else:
        if len(body_lines) > 500:
            r.warn(f"본문 {len(body_lines)}줄 — 500줄 안쪽 권장, 긴 내용은 references/로")
        else:
            r.ok(f"본문 {len(body_lines)}줄")
        steps = sum(1 for ln in body_lines if re.match(r"^\s*(\d+[.)]|-\s*\[\s?\]|#{2,3}\s*(step|단계))", ln, re.I))
        if steps == 0:
            r.warn("번호 매긴 절차가 보이지 않음 — '1. 2. 3.' 순서로 쓰면 건너뛰기가 줄어듦")
        nags = NAG_RE.findall(body)
        if len(nags) >= 6:
            r.warn(f"훈계형 표현 {len(nags)}회(반드시·철저히 등) — 결과 직전 빈칸 체크포인트로 바꿀 수 있는지 검토")

    # 참조 파일
    refs = set(REF_RE.findall(body))
    for m in MDLINK_RE.findall(body):
        if not re.match(r"^[a-z]+://", m) and not m.startswith("mailto:"):
            refs.add(m)
    missing = []
    for ref in sorted(refs):
        p = os.path.normpath(os.path.join(skill_dir, ref))
        if not os.path.exists(p):
            missing.append(ref)
    if missing:
        r.fail("본문이 가리키는 파일이 없음: " + ", ".join(missing))
    elif refs:
        r.ok(f"참조 파일 {len(refs)}개 모두 있음")

    # 폴더 내용
    junk = []
    for base, dirs, files in os.walk(skill_dir):
        for d in dirs:
            if d == "__pycache__":
                junk.append(os.path.relpath(os.path.join(base, d), skill_dir))
        for f in files:
            if f in JUNK or f.endswith(".pyc"):
                junk.append(os.path.relpath(os.path.join(base, f), skill_dir))
    if junk:
        (r.fail if upload else r.warn)("숨김·캐시 파일: " + ", ".join(sorted(junk)[:5])
                                       + " — 웹 업로드가 실패할 수 있으니 지우고 묶기")
    return r


def cmd_lint(a):
    total = OK
    texts = []
    for d in a.skill_dir:
        r = lint_skill(d, upload=a.upload)
        texts.append(r.text(f"스킬 점검: {os.path.basename(os.path.abspath(d))}"))
        total = max(total, r.code)
    _out("\n\n".join(texts), a.report)
    return total


# ───────────────────────── checkpoint ─────────────────────────
PLACEHOLDER_RE = re.compile(r"^(?:_{2,}|\?+|빈칸|\(?채울\s*것\)?|\(?빈칸\)?|tbd|todo|미기재|-|…|\.\.\.)$", re.I)
FIELD_RE = re.compile(r"^\s*[-*]\s*([^:：]+)[:：]\s*(.*)$")
PARA_TAG = re.compile(r"\[(\d{3,5})\]")


def parse_checkpoints(text):
    """'## 제목' 아래 '- 키: 값' 목록을 항목 하나로 읽는다."""
    items, cur = [], None
    for ln in text.splitlines():
        h = re.match(r"^\s*#{2,4}\s+(.*)$", ln)
        if h:
            cur = {"_title": h.group(1).strip(), "_fields": []}
            items.append(cur)
            continue
        m = FIELD_RE.match(ln)
        if m and cur is not None:
            key = m.group(1).strip()
            val = m.group(2).strip()
            cur[key] = val
            cur["_fields"].append(key)
    return [it for it in items if it["_fields"]]


def find_paragraph(text, num):
    """특허 공보식 단락 '[0042] ...'의 본문(다음 단락 번호 전까지)을 돌려준다."""
    num = num.strip().strip("[]")
    tags = list(PARA_TAG.finditer(text))
    for i, m in enumerate(tags):
        if m.group(1).lstrip("0") == num.lstrip("0") and len(m.group(1)) >= 3:
            end = tags[i + 1].start() if i + 1 < len(tags) else len(text)
            return text[m.end():end]
    return None


def check_item(it, root):
    r = Report()
    title = it["_title"]
    # 1) 빈칸
    blanks = [k for k in it["_fields"] if not it[k] or PLACEHOLDER_RE.match(it[k])]
    if blanks:
        r.fail(f"{title}: 빈칸 그대로 — {', '.join(blanks)}")
    fpath = it.get("파일") or it.get("file")
    quote = (it.get("인용") or it.get("quote") or "").strip()
    para = it.get("단락") or it.get("paragraph")
    line = it.get("줄") or it.get("line")
    if not fpath or (fpath in blanks):
        return r
    full = os.path.normpath(os.path.join(root, fpath))
    if not os.path.isfile(full):
        r.fail(f"{title}: 파일 없음 — {fpath}")
        return r
    text = _read(full)
    if not quote or "인용" in blanks or "quote" in blanks:
        return r
    nq = _norm(quote)
    if len(nq) < 8:
        r.warn(f"{title}: 인용이 너무 짧아(공백 빼고 {len(nq)}자) 대조 의미가 약함")
    located = False
    if para and para not in blanks:
        body = find_paragraph(text, para)
        elsewhere = [m.group(1) for m in PARA_TAG.finditer(text)
                     if nq in _norm(find_paragraph(text, m.group(1)) or "")]
        if body is None:
            hint = f" — 인용문은 [{elsewhere[0]}]에 있음" if elsewhere else ""
            r.fail(f"{title}: 단락 [{para.strip('[]')}] 이 {fpath}에 없음 (지어낸 단락 번호?){hint}")
            located = True
        elif nq in _norm(body):
            r.ok(f"{title}: 단락 [{para.strip('[]')}]에서 인용 확인")
            located = True
        else:
            hint = f" — 실제로는 [{elsewhere[0]}]에 있음" if elsewhere else " — 파일 어디에도 없음"
            r.fail(f"{title}: 단락 [{para.strip('[]')}]에 인용문이 없음{hint}")
            located = True
    if line and line not in blanks:
        lines = text.splitlines()
        try:
            n = int(re.sub(r"\D", "", line))
        except ValueError:
            r.fail(f"{title}: 줄 번호가 숫자가 아님 — {line}")
            return r
        if not 1 <= n <= len(lines):
            r.fail(f"{title}: 줄 {n} 은 범위 밖 (파일은 {len(lines)}줄)")
        else:
            window = "".join(lines[max(0, n - 2): n + 1])
            if nq in _norm(window):
                r.ok(f"{title}: {n}번째 줄에서 인용 확인")
            else:
                r.fail(f"{title}: {n}번째 줄 근처(±1)에 인용문이 없음")
        located = True
    if not located:
        if nq in _norm(text):
            r.warn(f"{title}: 인용은 파일에 있으나 위치(단락·줄)를 적지 않음")
        else:
            r.fail(f"{title}: 인용문이 {fpath}에 없음")
    return r


def cmd_checkpoint(a):
    items = parse_checkpoints(_read(a.file))
    total = Report()
    if not items:
        total.fail("체크포인트 항목('## 제목' + '- 키: 값')을 찾지 못함")
    for it in items:
        sub = check_item(it, a.root)
        if not sub.items:
            sub.ok(f"{it['_title']}: 빈칸 모두 채움")
        total.items.extend(sub.items)
    _out(total.text(f"체크포인트 대조: {os.path.basename(a.file)} ({len(items)}개 항목)"), a.report)
    return total.code


# ───────────────────────── sync ─────────────────────────
def _tree_hash(path):
    h = hashlib.sha256()
    for base, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc") or f in JUNK:
                continue
            p = os.path.join(base, f)
            h.update(os.path.relpath(p, path).replace(os.sep, "/").encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


def _skills_in(source):
    out = []
    for d in sorted(os.listdir(source)):
        p = os.path.join(source, d)
        if os.path.isdir(p) and os.path.isfile(os.path.join(p, "SKILL.md")):
            out.append(d)
    return out


def cmd_sync(a):
    src = os.path.abspath(os.path.expanduser(a.source))
    r = Report()
    if not os.path.isdir(src):
        r.fail(f"원본 폴더가 없음: {src}")
        _out(r.text("스킬 동기화"), a.report)
        return r.code
    skills = _skills_in(src) if not a.only else [s for s in a.only]
    if not skills:
        r.warn("원본에 SKILL.md가 든 스킬 폴더가 없음")
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    for tgt in a.target:
        tdir = os.path.abspath(os.path.expanduser(tgt))
        for s in skills:
            sp = os.path.join(src, s)
            tp = os.path.join(tdir, s)
            label = f"{s} → {tgt}"
            if os.path.islink(tp):
                real = os.path.realpath(tp)
                if real == os.path.realpath(sp):
                    r.ok(f"{label}: 링크 연결됨")
                    continue
                r.warn(f"{label}: 다른 곳을 가리키는 링크({real})")
                state = "other-link"
            elif os.path.isdir(tp):
                if _tree_hash(tp) == _tree_hash(sp):
                    r.ok(f"{label}: 복사본이 원본과 같음")
                    continue
                r.warn(f"{label}: 원본과 내용이 다름(옛 사본이거나 그쪽에서 고침)")
                state = "differs"
            else:
                state = "missing"
                r.warn(f"{label}: 없음 → {'연결' if a.mode == 'link' else '복사'} 필요")
            if not a.apply:
                continue
            if state in ("differs", "other-link"):
                if not a.force:
                    r.fail(f"{label}: 덮어쓰지 않음 — 어느 쪽이 맞는지 확인 후 --force (기존 것은 백업)")
                    continue
                bdir = os.path.join(tdir, ".skill-sync-backup", stamp)
                os.makedirs(bdir, exist_ok=True)
                if os.path.islink(tp):
                    os.unlink(tp)
                else:
                    shutil.move(tp, os.path.join(bdir, s))
            os.makedirs(tdir, exist_ok=True)
            done = None
            if a.mode == "link":
                try:
                    os.symlink(sp, tp, target_is_directory=True)
                    done = "링크 만듦"
                except (OSError, NotImplementedError) as e:
                    r.warn(f"{label}: 링크 실패({e.__class__.__name__}) — Windows는 개발자 모드/관리자 권한 필요. 복사로 대신함")
            if done is None:
                shutil.copytree(sp, tp, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", *JUNK))
                done = "복사함"
            # 처리한 항목의 경고를 정상으로 바꾼다
            r.items = [(lv, m) for lv, m in r.items if not (m.startswith(label + ":") and lv == WARN and "링크 실패" not in m)]
            r.ok(f"{label}: {done}")
    title = "스킬 동기화 " + ("(실행)" if a.apply else "(미리보기 — 바꾸려면 --apply)")
    _out(r.text(title), a.report)
    return r.code


# ───────────────────────── ledger (딥트윈 라이트) ─────────────────────────
def _ledger_paths(twin):
    twin = os.path.abspath(os.path.expanduser(twin))
    return twin, os.path.join(twin, "judgments.jsonl"), os.path.join(twin, "principles.md")


def _load_judgments(path):
    out = []
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    out.append(json.loads(ln))
    return out


def _approved_tags(pfile):
    if not os.path.isfile(pfile):
        return set()
    return set(re.findall(r"<!--\s*tag:\s*(.+?)\s*-->", _read(pfile)))


def cmd_ledger(a):
    twin, jfile, pfile = _ledger_paths(a.twin)
    os.makedirs(twin, exist_ok=True)
    js = _load_judgments(jfile)
    if a.action == "add":
        if not a.feedback:
            print("--feedback 이 필요합니다 (왜 그렇게 판단하는지 문장으로)")
            return FAIL
        rec = {
            "id": f"J{len(js) + 1:03d}", "date": _today(), "tag": a.tag or "미분류",
            "case": a.case or "", "draft": a.draft or "", "feedback": a.feedback,
        }
        with open(jfile, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"기록함: {rec['id']} [{rec['tag']}] → {os.path.relpath(jfile)}")
        return OK
    if a.action == "show":
        for j in js:
            print(f"{j['id']} {j['date']} [{j['tag']}] {j['feedback'][:80]}")
        print(f"총 {len(js)}건 · 승인된 원칙 태그: {', '.join(sorted(_approved_tags(pfile))) or '없음'}")
        return OK
    if a.action == "promote":
        done = _approved_tags(pfile)
        groups = {}
        for j in js:
            groups.setdefault(j["tag"], []).append(j)
        cands = [(t, g) for t, g in groups.items() if len(g) >= a.min and t not in done and t != "미분류"]
        lines = [f"# 원칙 승격 후보 (같은 태그 {a.min}건 이상, 아직 승인 안 됨)", ""]
        if not cands:
            lines.append("후보 없음 — 피드백이 더 쌓이면 다시 실행하세요.")
        for t, g in sorted(cands, key=lambda x: -len(x[1])):
            lines.append(f"## {t} ({len(g)}건)")
            for j in g:
                lines.append(f"- {j['id']}: {j['feedback']}")
            lines.append(f"- 승인 명령: python tools/agentkit.py ledger approve --twin {a.twin} --tag \"{t}\" --principle \"(사람이 다듬은 한 문장)\"")
            lines.append("")
        lines.append("※ 후보는 자동으로 원칙이 되지 않습니다. 전문가가 문장을 다듬어 approve 해야 principles.md에 들어갑니다.")
        _out("\n".join(lines), a.report)
        return WARN if cands else OK
    if a.action == "approve":
        if not (a.tag and a.principle):
            print("--tag 와 --principle 이 필요합니다")
            return FAIL
        ids = [j["id"] for j in js if j["tag"] == a.tag]
        if not ids:
            print(f"태그 '{a.tag}'의 판단 기록이 없습니다")
            return FAIL
        new = not os.path.isfile(pfile)
        with open(pfile, "a", encoding="utf-8") as f:
            if new:
                f.write("# 원칙 (사람이 승인한 것만)\n\n")
            f.write(f"- {a.principle} (근거: {', '.join(ids)} · 승인 {_today()}) <!-- tag: {a.tag} -->\n")
        print(f"원칙 추가: {os.path.relpath(pfile)} ← [{a.tag}] 근거 {len(ids)}건")
        return OK
    return FAIL


# ───────────────────────── log / health ─────────────────────────
def cmd_log(a):
    rec = {"time": _dt.datetime.now().isoformat(timespec="seconds"), "step": a.step,
           "tokens": a.tokens, "seconds": a.seconds}
    if a.checkpoint:
        rec["checkpoint"] = a.checkpoint
        rec["pass"] = a.passed.lower() in ("y", "yes", "true", "1", "통과")
    if a.note:
        rec["note"] = a.note
    os.makedirs(os.path.dirname(os.path.abspath(a.file)), exist_ok=True)
    with open(a.file, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"기록: {a.file} ← 단계 {a.step}")
    return OK


def cmd_health(a):
    r = Report()
    recs = []
    with open(a.file, "r", encoding="utf-8") as f:
        for i, ln in enumerate(f, 1):
            ln = ln.strip()
            if not ln:
                continue
            try:
                recs.append(json.loads(ln))
            except json.JSONDecodeError:
                r.fail(f"{i}번째 줄이 JSON이 아님")
    tokens = sum(int(x.get("tokens") or 0) for x in recs)
    secs = sum(float(x.get("seconds") or 0) for x in recs)
    r.ok(f"기록 {len(recs)}건 · 토큰 합계 {tokens:,} · 시간 합계 {secs:,.0f}초")
    if tokens > a.max_tokens:
        r.fail(f"토큰 합계가 한도 {a.max_tokens:,} 초과 — 루프를 멈추고 작업대(컨텍스트)를 정리")
    elif tokens > a.max_tokens * 0.8:
        r.warn(f"토큰 합계가 한도의 80% 넘음({tokens:,}/{a.max_tokens:,})")
    for x in recs:
        if float(x.get("seconds") or 0) > a.max_seconds:
            r.warn(f"단계 {x.get('step')}: {x.get('seconds')}초 — 지연 한도 {a.max_seconds}초 초과(자료 검색 병목?)")
    fails = {}
    streak = {}
    for x in recs:
        cp = x.get("checkpoint")
        if not cp:
            continue
        if x.get("pass") is False:
            fails[cp] = fails.get(cp, 0) + 1
            streak[cp] = streak.get(cp, 0) + 1
        else:
            streak[cp] = 0
    for cp, n in fails.items():
        if streak.get(cp, 0) >= a.max_fail:
            r.fail(f"체크포인트 {cp}: 연속 {streak[cp]}회 실패 — 사람 검토로 넘김(같은 시도 반복 중단)")
        elif n >= a.max_fail:
            r.warn(f"체크포인트 {cp}: 누적 {n}회 실패")
    _out(r.text(f"헬스 체크: {os.path.basename(a.file)}"), a.report)
    return r.code


# ───────────────────────── main ─────────────────────────
def build_parser():
    p = argparse.ArgumentParser(prog="agentkit.py", description="에이전트·스킬 관리 표준 도구")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("lint", help="스킬 패키지 점검")
    s.add_argument("skill_dir", nargs="+")
    s.add_argument("--upload", action="store_true", help="웹 업로드 전 점검(캐시 파일을 실패로)")
    s.add_argument("--report")
    s.set_defaults(func=cmd_lint)

    s = sub.add_parser("checkpoint", help="빈칸 체크포인트를 원본과 대조")
    s.add_argument("file")
    s.add_argument("--root", default=".", help="파일 경로의 기준 폴더")
    s.add_argument("--report")
    s.set_defaults(func=cmd_checkpoint)

    s = sub.add_parser("sync", help="원본 스킬 폴더를 여러 서랍에 연결·복사")
    s.add_argument("--source", required=True)
    s.add_argument("--target", action="append", required=True)
    s.add_argument("--only", action="append", help="이 스킬만")
    s.add_argument("--mode", choices=["link", "copy"], default="copy")
    s.add_argument("--apply", action="store_true")
    s.add_argument("--force", action="store_true", help="다른 내용이면 백업 후 덮어쓰기")
    s.add_argument("--report")
    s.set_defaults(func=cmd_sync)

    s = sub.add_parser("ledger", help="전문가 피드백 원장(딥트윈 라이트)")
    s.add_argument("action", choices=["add", "show", "promote", "approve"])
    s.add_argument("--twin", required=True, help="도메인별 폴더 (예: memory/twin-obviousness)")
    s.add_argument("--tag")
    s.add_argument("--case")
    s.add_argument("--draft", help="에이전트 초안 요지")
    s.add_argument("--feedback")
    s.add_argument("--principle")
    s.add_argument("--min", type=int, default=3)
    s.add_argument("--report")
    s.set_defaults(func=cmd_ledger)

    s = sub.add_parser("log", help="작업 기록 한 줄(JSONL)")
    s.add_argument("file")
    s.add_argument("--step", required=True)
    s.add_argument("--tokens", type=int, default=0)
    s.add_argument("--seconds", type=float, default=0)
    s.add_argument("--checkpoint")
    s.add_argument("--passed", default="yes")
    s.add_argument("--note")
    s.set_defaults(func=cmd_log)

    s = sub.add_parser("health", help="토큰·지연·반복 실패 점검")
    s.add_argument("file")
    s.add_argument("--max-tokens", type=int, default=150000)
    s.add_argument("--max-seconds", type=float, default=90)
    s.add_argument("--max-fail", type=int, default=3)
    s.add_argument("--report")
    s.set_defaults(func=cmd_health)
    return p


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    a = build_parser().parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
