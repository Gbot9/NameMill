"""Generate NameMill icon.png / icon.ico: amber tile, three name bars, chevron."""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from png import write_ico, write_png  # noqa: E402

S = 256
SS = 4
TILE_TOP = (180, 83, 9)     # amber-700
TILE_BOT = (120, 53, 15)    # amber-900
BAR = (255, 247, 237)       # cream
BULLET = (253, 230, 138)    # amber-200
CHEV = (255, 255, 255)


def rounded(x, y, x0, y0, x1, y1, r) -> bool:
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def seg(x, y, x0, y0, x1, y1, w) -> bool:
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
    return math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= w / 2


def sample(x: float, y: float):
    if not rounded(x, y, 8, 8, 248, 248, 54):
        return (0, 0, 0, 0)
    t = (y - 8) / 240.0
    bg = tuple(int(TILE_TOP[i] + (TILE_BOT[i] - TILE_TOP[i]) * t) for i in range(3))
    col = bg
    rows = ((92, 118), (124, 140), (146, 162))   # (y0, y1)
    widths = (106, 88, 70)
    for i, (y0, y1) in enumerate(rows):
        if y0 <= y <= y1 and 62 <= x <= 62 + widths[i]:
            col = BAR
    if 46 <= x <= 58 and (92 <= y <= 104 or 124 <= y <= 136 or 146 <= y <= 158):
        col = BULLET
    # ">" chevron on the right
    if seg(x, y, 168, 100, 196, 128, 15) or seg(x, y, 196, 128, 168, 156, 15):
        col = CHEV
    return (col[0], col[1], col[2], 255)


def render():
    out, n = [], SS * SS
    for py in range(S):
        for px in range(S):
            pr = pg = pb = pa = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    r, g, b, a = sample(px + (sx + 0.5) / SS, py + (sy + 0.5) / SS)
                    af = a / 255.0
                    pr += r * af
                    pg += g * af
                    pb += b * af
                    pa += af
            if pa <= 0:
                out.append((0, 0, 0, 0))
                continue
            out.append((int(round(pr / pa)), int(round(pg / pa)),
                        int(round(pb / pa)), int(round(255 * pa / n))))
    return out


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    px = render()
    rows = []
    for y in range(S):
        row = bytearray()
        for x in range(S):
            r, g, b, _ = px[y * S + x]
            row += bytes((r, g, b))
        rows.append(bytes(row))
    write_png(os.path.join(here, "icon.png"), S, S, rows)
    write_ico(os.path.join(here, "icon.ico"), S, px)
    print("wrote NameMill icon.png + icon.ico")
    return 0


if __name__ == "__main__":
    sys.exit(main())
