"""폴더 안 문서를 MarkItDown으로 한꺼번에 .md로 바꾼다 — 원본은 건드리지 않는다.

  python tools/md_batch.py --in "D:\\연습\\원본" --out "D:\\연습\\결과"
  python tools/md_batch.py --in in --out out --cmd uvx --cmd-arg --from --cmd-arg "markitdown[all]" --cmd-arg markitdown

규칙
  - 결과 폴더가 원본 폴더와 같거나 그 안에 있으면 멈춘다(덮어쓰기·섞임 방지).
  - 결과 이름은 <원래이름>.<확장자>.md (report.pdf 와 report.docx 가 부딪히지 않게).
  - 이미 있는 결과는 건너뛴다(--overwrite 로만 다시 만든다).
  - 명령은 셸을 거치지 않고 인자 목록으로 넘겨 파일명 띄어쓰기에도 안전하다.
  - 끝나면 결과 폴더에 _convert_log.csv 를 남긴다.
표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_EXT = [".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm", ".csv",
               ".json", ".xml", ".epub", ".msg", ".zip"]


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def plan(src_dir: Path, out_dir: Path, exts: list[str]) -> list[tuple[Path, Path]]:
    jobs = []
    for f in sorted(src_dir.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in exts:
            continue
        if f.name.startswith("~$"):  # 열려 있는 오피스 임시 파일
            continue
        rel = f.relative_to(src_dir)
        jobs.append((f, out_dir / rel.parent / (rel.name + ".md")))
    return jobs


def run(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="문서 폴더 → .md 일괄 변환(원본 보호)")
    ap.add_argument("--in", dest="src", required=True, help="원본(복사본) 폴더")
    ap.add_argument("--out", dest="out", required=True, help="결과 폴더(원본 밖)")
    ap.add_argument("--cmd", default="markitdown", help="변환 명령(기본 markitdown)")
    ap.add_argument("--cmd-arg", action="append", default=[], help="명령 앞쪽 인자(여러 번)")
    ap.add_argument("--ext", action="append", help="대상 확장자(여러 번, 예: --ext .pdf)")
    ap.add_argument("--overwrite", action="store_true", help="이미 있는 결과도 다시 만들기")
    ap.add_argument("--timeout", type=int, default=600, help="파일당 제한 시간(초)")
    a = ap.parse_args(argv)

    src, out = Path(a.src), Path(a.out)
    if not src.is_dir():
        print(f"[멈춤] 원본 폴더가 없습니다: {src}")
        return 2
    if is_inside(out, src):
        print("[멈춤] 결과 폴더가 원본 폴더와 같거나 그 안에 있습니다. 원본 밖의 새 폴더를 지정하세요.")
        return 2
    exts = [e if e.startswith(".") else "." + e for e in (a.ext or DEFAULT_EXT)]
    exts = [e.lower() for e in exts]
    jobs = plan(src, out, exts)
    if not jobs:
        print("[알림] 변환할 파일이 없습니다.")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    log = []
    ok = fail = skip = 0
    for f, dst in jobs:
        if dst.exists() and not a.overwrite:
            skip += 1
            log.append([str(f), str(dst), "건너뜀(이미 있음)", dst.stat().st_size, 0, ""])
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        cmd = [a.cmd, *a.cmd_arg, str(f), "-o", str(dst)]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=a.timeout)
            err = (p.stderr or "").strip().splitlines()
            if p.returncode == 0 and dst.exists():
                ok += 1
                size = dst.stat().st_size
                status = "성공" if size > 0 else "성공(빈 결과: 스캔 PDF 의심)"
                log.append([str(f), str(dst), status, size, round(time.time() - t0, 2), ""])
            else:
                fail += 1
                log.append([str(f), str(dst), "실패", 0, round(time.time() - t0, 2),
                            err[-1] if err else f"종료 코드 {p.returncode}"])
        except FileNotFoundError:
            print(f"[멈춤] 변환 명령을 찾지 못했습니다: {a.cmd} — 가상환경을 켰는지, 설치했는지 확인하세요.")
            return 3
        except subprocess.TimeoutExpired:
            fail += 1
            log.append([str(f), str(dst), "실패(시간 초과)", 0, a.timeout, ""])
        print(f"  {log[-1][2]:<24} {f.name}")
    with open(out / "_convert_log.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["원본", "결과", "상태", "결과 바이트", "초", "오류"])
        w.writerows(log)
    print(f"\n성공 {ok} · 실패 {fail} · 건너뜀 {skip} → {out / '_convert_log.csv'}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(run())
