#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sprite_sheet.py — 4프레임 걷기 스프라이트 시트(PNG)를 표준 라이브러리만으로 만드는 도구

오른쪽을 보는 캐릭터 4프레임만 그리고, 왼쪽은 게임 코드에서 좌우 반전(scale(-1,1))으로 처리한다.
그래서 그림 파일은 절반으로 줄고, 고칠 때도 한 방향만 고치면 된다.

  python tools/sprite_sheet.py -o examples/survivor-game/hero.png            (기본 16px × 배율 4)
  python tools/sprite_sheet.py -o hero.png --scale 3 --color 2f80ed
"""
import argparse
import struct
import sys
import zlib

# 16x16 바탕 그림: . 투명, K 윤곽, S 피부, C 옷, E 눈, B 신발
BASE = [
    "................",
    "......KKKK......",
    ".....KSSSSK.....",
    ".....KSSSEK.....",
    ".....KSSSSK.....",
    "......KKKK......",
    ".....KCCCCK.....",
    "....KCCCCCCK....",
    "....KCCCCCCK....",
    "....KSCCCCSK....",
    ".....KCCCCK.....",
    ".....KCCCCK.....",
]
# 다리 4프레임(아래 4줄): 접촉 → 지나감 → 반대 접촉 → 지나감
LEGS = [
    ["....KCK..KCK....", "...KCK....KCK...", "...KBK....KBK...", "...KKK....KKK..."],
    [".....KCKKCK.....", ".....KCKKCK.....", ".....KBKKBK.....", ".....KKKKKK....."],
    ["....KCK..KCK....", "....KCK...KCK...", "...KBK.....KBK..", "...KKK.....KKK.."],
    [".....KCKKCK.....", "......KCKC......", "......KBKB......", "......KKKK......"],
]


def hex_rgb(h):
    h = h.strip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def frames(cloth):
    pal = {".": (0, 0, 0, 0), "K": (34, 34, 46, 255), "S": (246, 206, 168, 255),
           "C": cloth + (255,), "E": (20, 20, 30, 255), "B": (110, 70, 40, 255)}
    out = []
    for i, legs in enumerate(LEGS):
        rows = BASE + legs
        bob = 0 if i % 2 == 0 else 1  # 지나가는 프레임은 몸이 1px 내려감
        grid = [["."] * 16 for _ in range(16)]
        for y, row in enumerate(rows):
            yy = y + (bob if y < len(BASE) else 0)
            if 0 <= yy < 16:
                for x, ch in enumerate(row):
                    if ch != ".":
                        grid[yy][x] = ch
        out.append([[pal[c] for c in r] for r in grid])
    return out


def png_bytes(pixels):
    """pixels: [[(r,g,b,a), ...], ...] → PNG(RGBA8) 바이트."""
    h, w = len(pixels), len(pixels[0])
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for p in row:
            raw.extend(p)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def sheet(scale=4, color="2f80ed"):
    fr = frames(hex_rgb(color))
    size = 16 * scale
    img = [[(0, 0, 0, 0)] * (size * 4) for _ in range(size)]
    for f, grid in enumerate(fr):
        for y in range(16):
            for x in range(16):
                p = grid[y][x]
                if p[3] == 0:
                    continue
                for dy in range(scale):
                    row = img[y * scale + dy]
                    for dx in range(scale):
                        row[f * size + x * scale + dx] = p
    return img


def main(argv=None):
    ap = argparse.ArgumentParser(description="4프레임 걷기 스프라이트 시트 만들기")
    ap.add_argument("-o", "--output", default="hero.png")
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--color", default="2f80ed", help="옷 색(16진수)")
    a = ap.parse_args(argv)
    img = sheet(a.scale, a.color)
    with open(a.output, "wb") as f:
        f.write(png_bytes(img))
    w, h = len(img[0]), len(img)
    print(f"만듦: {a.output} ({w}×{h}, 프레임 4개 × {w // 4}px) — 왼쪽 이동은 코드에서 좌우 반전")
    return 0


if __name__ == "__main__":
    sys.exit(main())
