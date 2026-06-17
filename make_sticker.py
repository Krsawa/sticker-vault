#!/usr/bin/env python3
"""
Cut the head out of the robot image and give it a sticker-style stroke.

Usage:
    python3 make_sticker.py SOURCE [--box L T R B] [--stroke 18] [--color 255,255,255]

- SOURCE: path to the robot image (PNG with transparency preferred).
- --box: crop rectangle for the head in pixels. If omitted, the script
         auto-crops to the alpha bounding box of the TOP portion of the image.
- --stroke: outline thickness in px (default 18).
- --color: stroke color R,G,B (default white).

Writes assets/head.png (the clean cutout) — used by index.html.
"""
import argparse, os
from PIL import Image, ImageFilter, ImageDraw, ImageOps
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def round_bottom(im, chin_frac=0.92, radius_mult=1.0):
    """Clip the flat bottom (the slice through the neck/collar) to a wide arc that
    matches the helmet's sphere, so the silhouette — and therefore the stroke —
    curves around the chin instead of running straight across."""
    im = im.crop(im.getbbox())
    a = np.array(im.split()[3])
    h, w = a.shape
    # head center x = midpoint of the widest opaque row
    widths = [(np.where(row > 40)[0]) for row in a]
    widest = max(widths, key=lambda xs: (xs.max() - xs.min()) if len(xs) else -1)
    cx = float((widest.min() + widest.max()) / 2) if len(widest) else w / 2
    chin_y = h * chin_frac           # lowest point of the rounded chin
    R = w * radius_mult              # big radius => gentle, sphere-like bottom arc
    cy = chin_y - R                  # center sits high; only the bottom arc clips

    disc = Image.new("L", (w, h), 0)
    ImageDraw.Draw(disc).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    new_alpha = np.minimum(a, np.array(disc))
    out = im.copy()
    out.putalpha(Image.fromarray(new_alpha))
    return out.crop(out.getbbox())


def alpha_or_white(im):
    """Return an RGBA image: use existing alpha, else knock out near-white bg."""
    im = im.convert("RGBA")
    a = np.array(im)
    if a[..., 3].min() == 255:  # fully opaque -> treat near-white as background
        rgb = a[..., :3].astype(int)
        white = (rgb > 244).all(axis=-1)
        a[white, 3] = 0
        im = Image.fromarray(a, "RGBA")
    return im


def _dt1d(f):
    """1-D squared distance transform (Felzenszwalb & Huttenlocher)."""
    n = len(f)
    d = np.empty(n)
    v = np.zeros(n, dtype=int)
    z = np.empty(n + 1)
    k = 0
    v[0] = 0
    z[0] = -np.inf
    z[1] = np.inf
    for q in range(1, n):
        s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        while s <= z[k]:
            k -= 1
            s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k])
        k += 1
        v[k] = q
        z[k] = s
        z[k + 1] = np.inf
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        d[q] = (q - v[k]) ** 2 + f[v[k]]
    return d


def edt_outside(mask):
    """Euclidean distance from each pixel to the nearest True pixel of `mask`."""
    INF = 1e20
    f = np.where(mask, 0.0, INF)
    for i in range(f.shape[0]):
        f[i, :] = _dt1d(f[i, :])
    for j in range(f.shape[1]):
        f[:, j] = _dt1d(f[:, j])
    return np.sqrt(f)


def add_sticker_stroke(im, stroke=14, color=(255, 255, 255)):
    """Outline the silhouette with a CIRCULAR, anti-aliased stroke of width `stroke`.
    Built from a true distance transform so it follows the contour smoothly and —
    at a modest width — dips into concavities instead of bridging them."""
    pad = stroke + 6
    im = ImageOps.expand(im, border=pad, fill=(0, 0, 0, 0))
    alpha = np.array(im.split()[3])
    inside = alpha > 40
    dist = edt_outside(inside)              # 0 inside the art, grows outward
    # Anti-aliased band: full opacity up to `stroke`, 1px feather at the edge.
    band = np.clip(stroke + 0.5 - dist, 0.0, 1.0)
    band[inside] = 1.0                      # stroke sits fully behind the art too
    stroke_alpha = (band * 255).astype(np.uint8)

    canvas = Image.new("RGBA", im.size, (0, 0, 0, 0))
    stroke_layer = Image.new("RGBA", im.size, color + (0,))
    stroke_layer.putalpha(Image.fromarray(stroke_alpha))
    canvas.alpha_composite(stroke_layer)
    canvas.alpha_composite(im)
    return canvas.crop(canvas.getbbox())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--box", nargs=4, type=int, metavar=("L", "T", "R", "B"))
    ap.add_argument("--stroke", type=int, default=18)
    ap.add_argument("--color", default="255,255,255")
    ap.add_argument("--no-round", action="store_true",
                    help="skip the rounded-bottom clip (keep the flat cut)")
    ap.add_argument("--chin", type=float, default=0.92,
                    help="lowest point of the chin as a fraction of head height")
    ap.add_argument("--radius", type=float, default=1.0,
                    help="bottom-arc radius as a multiple of head width (bigger=flatter)")
    a = ap.parse_args()

    im = alpha_or_white(Image.open(a.source))

    if a.box:
        head = im.crop(tuple(a.box))
    else:
        # Auto: take alpha bbox, then keep the top 42% (the head/helmet region).
        bbox = im.getbbox()
        l, t, r, b = bbox
        head = im.crop((l, t, r, t + int((b - t) * 0.42)))

    head = head.crop(head.getbbox())  # tighten to content
    if not a.no_round:
        head = round_bottom(head, chin_frac=a.chin, radius_mult=a.radius)
    sticker = add_sticker_stroke(head, stroke=a.stroke,
                                 color=tuple(int(x) for x in a.color.split(",")))

    out = os.path.join(HERE, "public", "head.png")
    sticker.save(out)
    print(f"wrote {out}  size={sticker.size}")


if __name__ == "__main__":
    main()
