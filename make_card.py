#!/usr/bin/env python3
"""
Wrap the robot head in a Panini-style player card (ref: playeralbum.com).

3:4 card, thick white die-cut border, sky-blue vertical gradient interior,
the robot head as the "portrait", jersey number + first/last name bottom-left,
stars bottom-right, soft symmetric shadow (looks fine while tumbling).

    python3 make_card.py SOURCE [--box L T R B] [--first STAR] [--last BYTE]
        [--number 01] [--top 150,200,240] [--bottom 74,144,200]

Writes public/card.png — used by index.html as the sticker texture.
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = "/System/Library/Fonts/Supplemental"
BLACK_FONT = os.path.join(FONTS, "Arial Black.ttf")

W, H = 820, 1120
RAD = 70          # outer corner radius
BORDER = 26       # white frame thickness


def cut_head(src, box):
    im = Image.open(src).convert("RGBA")
    head = im.crop(tuple(box)) if box else im
    return head.crop(head.getbbox())


def vgrad(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None]
    arr = (np.array(top)[None, :] * (1 - t) + np.array(bottom)[None, :] * t).astype(np.uint8)
    return Image.fromarray(np.repeat(arr[:, None, :], w, axis=1), "RGB").convert("RGBA")


def star(draw, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -np.pi / 2 + i * np.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * np.cos(ang), cy + rr * np.sin(ang)))
    draw.polygon(pts, fill=fill)


def text_with_shadow(draw, xy, s, font, fill, anchor, shadow=(8, 18, 40, 150), off=4):
    x, y = xy
    draw.text((x + off, y + off), s, font=font, fill=shadow, anchor=anchor)
    draw.text((x, y), s, font=font, fill=fill, anchor=anchor)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--box", nargs=4, type=int, default=[92, 42, 250, 226])
    ap.add_argument("--first", default="STAR")
    ap.add_argument("--last", default="BYTE")
    ap.add_argument("--number", default="01")
    ap.add_argument("--top", default="150,200,240")
    ap.add_argument("--bottom", default="74,144,200")
    a = ap.parse_args()
    top = tuple(int(x) for x in a.top.split(","))
    bottom = tuple(int(x) for x in a.bottom.split(","))

    # --- interior (inside the white border) ---
    cw, ch = W - 2 * BORDER, H - 2 * BORDER
    content = vgrad((cw, ch), top, bottom)
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw - 1, ch - 1], radius=RAD - BORDER, fill=255)
    content.putalpha(mask)

    # subtle inner glow behind the head
    glow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cw * 0.1, ch * 0.02, cw * 0.9, ch * 0.62],
                                 fill=(255, 255, 255, 60))
    content.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))

    # --- robot head as the portrait ---
    head = cut_head(a.source, a.box)
    scale = (cw * 0.86) / head.width
    head = head.resize((int(head.width * scale), int(head.height * scale)), Image.LANCZOS)
    hx = (cw - head.width) // 2
    hy = int(ch * 0.05)
    # soft contact shadow under the head
    hs = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(hs).ellipse([hx + head.width * 0.15, hy + head.height * 0.82,
                                hx + head.width * 0.85, hy + head.height * 1.02],
                               fill=(10, 30, 60, 120))
    content.alpha_composite(hs.filter(ImageFilter.GaussianBlur(22)))
    content.alpha_composite(head, (hx, hy))

    # --- text block (bottom-left) ---
    d = ImageDraw.Draw(content)
    f_last = ImageFont.truetype(BLACK_FONT, 132)
    f_first = ImageFont.truetype(BLACK_FONT, 46)
    f_num = ImageFont.truetype(BLACK_FONT, 150)
    mx = 44
    y = ch - 56                          # baseline, stacking upward (skips empties)

    def line(s, font, fill, gap):
        nonlocal y
        if not s:
            return
        text_with_shadow(d, (mx, y), s, font, fill, "ls")
        h = font.getbbox(s)[3] - font.getbbox(s)[1]
        y -= h + gap

    line(a.last.upper(), f_last, (255, 255, 255, 255), 14)
    line(a.first.upper(), f_first, (235, 245, 255, 255), 18)
    line(a.number, f_num, (255, 255, 255, 255), 0)

    # --- stars bottom-right ---
    for i in range(3):
        star(d, cw - 60 - i * 56, ch - 80, 22, (255, 214, 90, 255))

    # --- white card frame + symmetric shadow ---
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, W - 1, H - 1], radius=RAD, fill=(255, 255, 255, 255))
    card.alpha_composite(content, (BORDER, BORDER))

    PAD = 60
    canvas = Image.new("RGBA", (W + 2 * PAD, H + 2 * PAD), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([PAD, PAD, PAD + W, PAD + H], radius=RAD, fill=(6, 14, 34, 160))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
    canvas.alpha_composite(card, (PAD, PAD))
    out = canvas.crop(canvas.getbbox())

    path = os.path.join(HERE, "public", "card.png")
    out.save(path)
    print(f"wrote {path}  size={out.size}")


if __name__ == "__main__":
    main()
