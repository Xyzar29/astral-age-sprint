#!/usr/bin/env python3
"""
Astral Age Sprint — "The Traveller of the Seventh Sigil"
A 60-second vertical pilot for an 80s New Age space-magic fantasy series.

Everything is generated procedurally by this program: nebula skies, chrome
geometry, glowing sigils, the hooded traveller, and a synthesized synth-pad
soundtrack. No borrowed images, clips, music or characters.

Run:  python3 render.py [--out video.mp4] [--seconds 60]
Writes the MP4 and prints its path.
"""

import argparse
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280          # final frame size (vertical 9:16)
BW, BH = 792, 1408        # overscan background size for camera moves
FPS = 24
DURATION = 60.0
N_SHOTS = 8
SHOT_LEN = DURATION / N_SHOTS

rng_global = np.random.default_rng(19860711)

# ---------------------------------------------------------------- palette
INK      = (11, 6, 32)     # deep space indigo
VIOLET   = (75, 29, 122)
MAGENTA  = (255, 46, 136)
PINK     = (255, 122, 217)
CYAN     = (41, 230, 255)
TEAL     = (10, 255, 194)
GOLD     = (255, 209, 102)
CHROME   = (223, 232, 255)
DARK     = (16, 10, 40)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(w, h, stops):
    """Vertical gradient. stops: list of (pos0..1, rgb)."""
    ys = np.linspace(0, 1, h)
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = ys[y]
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]
            p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                f = 0.0 if p1 == p0 else (t - p0) / (p1 - p0)
                arr[y, :, :] = lerp(c0, c1, f)
                break
        else:
            arr[y, :, :] = stops[-1][1]
    return Image.fromarray(arr, "RGB")


def nebula_layer(w, h, seed, blobs, palette, alpha=1.0):
    """Soft airbrushed nebula clouds: low-res random blobs, upscaled + blurred."""
    rng = np.random.default_rng(seed)
    small_w, small_h = 48, 84
    layer = np.zeros((small_h, small_w, 3), dtype=np.float32)
    for _ in range(blobs):
        cx, cy = rng.uniform(0, small_w), rng.uniform(0, small_h)
        r = rng.uniform(6, 22)
        col = np.array(palette[rng.integers(len(palette))], dtype=np.float32)
        yy, xx = np.mgrid[0:small_h, 0:small_w]
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
        g = np.exp(-d2 * 2.2) * rng.uniform(0.35, 0.9)
        layer += g[..., None] * col[None, None, :]
    layer = np.clip(layer, 0, 255).astype(np.uint8)
    img = Image.fromarray(layer, "RGB").resize((w, h), Image.BILINEAR)
    img = img.filter(ImageFilter.GaussianBlur(28))
    if alpha < 1.0:
        black = Image.new("RGB", (w, h), (0, 0, 0))
        img = Image.blend(black, img, alpha)
    return img


def star_field(w, h, seed, n=260, bright=10):
    """Stars on a transparent layer; a few get a cross flare."""
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.5, 1.9)
        a = int(rng.uniform(90, 255))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
    for _ in range(bright):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.7)
        r = rng.uniform(2.2, 3.6)
        a = int(rng.uniform(200, 255))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        L = r * 4.5
        d.line([x - L, y, x + L, y], fill=(255, 255, 255, a // 2), width=1)
        d.line([x, y - L, x, y + L], fill=(255, 255, 255, a // 2), width=1)
    return layer


def glow_sprite(size, color, core=(255, 255, 255)):
    """Radial glow sprite (RGBA) used for orbs, sigils and rim light."""
    s = size
    yy, xx = np.mgrid[0:s, 0:s]
    cx = cy = s / 2.0
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (s / 2.0)
    fall = np.clip(1.0 - dist, 0, 1) ** 2.2
    arr = np.zeros((s, s, 4), dtype=np.uint8)
    arr[..., 0] = color[0]
    arr[..., 1] = color[1]
    arr[..., 2] = color[2]
    arr[..., 3] = (fall * 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    core_r = max(2, int(s * 0.10))
    d = ImageDraw.Draw(img)
    d.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r],
              fill=core + (255,))
    return img


def draw_planet(img, cx, cy, r, base, rim, ring=True):
    """A chrome-pearl ringed planet: smooth radial shading, crescent, ring
    drawn half behind / half in front of the disc."""
    import numpy as _np
    d = ImageDraw.Draw(img, "RGBA")
    if ring:
        # back half of the ring (upper arc), dim
        d.arc([cx - r * 1.62, cy - r * 0.36, cx + r * 1.62, cy + r * 0.36],
              start=180, end=360, fill=rim + (110,), width=max(2, int(r * 0.03)))
        d.arc([cx - r * 1.78, cy - r * 0.30, cx + r * 1.78, cy + r * 0.30],
              start=180, end=360, fill=(255, 255, 255, 55), width=2)
    # disc: smooth radial gradient via numpy, lit from upper-left
    size = 2 * r + 4
    yy, xx = _np.mgrid[0:size, 0:size]
    dx = (xx - r - 2) / r
    dy = (yy - r - 2) / r
    dist = _np.sqrt(dx ** 2 + dy ** 2)
    inside = dist <= 1.0
    shade = _np.clip(dist, 0, 1) ** 1.4 * 0.55
    lx, ly = -0.55, -0.62  # light direction
    lit = _np.clip(1.0 - ((dx - lx) ** 2 + (dy - ly) ** 2) / 2.6, 0, 1) ** 2
    base_arr = _np.array(base, dtype=float)
    dark = _np.array((10, 7, 28), dtype=float)
    rgb = base_arr[None, None, :] * (1 - shade[..., None]) \
        + dark[None, None, :] * shade[..., None]
    rgb += lit[..., None] * 55.0
    # faint horizontal bands
    band = (_np.sin(dy * 9.0) * 0.5 + 0.5) * 10.0
    rgb += band[..., None]
    alpha = (inside * 255).astype(_np.uint8)
    disc = Image.fromarray(_np.clip(rgb, 0, 255).astype(_np.uint8), "RGB")
    disc.putalpha(Image.fromarray(alpha, "L"))
    img.alpha_composite(disc, (cx - r - 2, cy - r - 2))
    d = ImageDraw.Draw(img, "RGBA")
    # bright crescent on the lit side
    d.arc([cx - r, cy - r, cx + r, cy + r], start=190, end=330,
          fill=rim + (230,), width=max(3, int(r * 0.05)))
    if ring:
        # front half of the ring (lower arc), bright
        d.arc([cx - r * 1.62, cy - r * 0.36, cx + r * 1.62, cy + r * 0.36],
              start=0, end=180, fill=rim + (215,), width=max(3, int(r * 0.045)))
    return img


def ridge(img, y_base, amp, seed, color, jagged=0.5):
    """A dark mountain/dune ridge silhouette across the lower frame."""
    rng = np.random.default_rng(seed)
    w, h = img.size
    pts = [(0, h), (0, y_base)]
    x = 0
    while x < w:
        x += rng.uniform(30, 90)
        pts.append((min(x, w), y_base - rng.uniform(0, amp) * (0.4 + jagged)))
    pts.append((w, y_base))
    pts.append((w, h))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts, fill=color + (255,))
    # faint top edge light
    edge = pts[1:-2]
    if len(edge) > 1:
        d.line(edge, fill=(255, 160, 220, 70), width=2)
    return img


def chrome_pyramid(d, apex, base_y, half_w, tint, sheen=True):
    """A chrome pyramid / shard: coloured gradient face + bright edge."""
    ax, ay = apex
    x0, x1 = ax - half_w, ax + half_w
    # face gradient: dark tinted base -> bright band -> pale tip
    dark = tuple(int(c * 0.30) for c in tint)
    bright = lerp(tint, (250, 252, 255), 0.55)
    steps = 24
    for k in range(steps):
        f0 = k / steps
        f1 = (k + 1) / steps
        y0 = ay + (base_y - ay) * f0
        y1 = ay + (base_y - ay) * f1
        band = max(0.0, 1.0 - abs(f0 - 0.42) / 0.42)
        col = lerp(dark, bright, band)
        col = lerp(col, (24, 18, 52), f0 * 0.30)
        xa0 = ax - half_w * f0
        xa1 = ax + half_w * f0
        xb0 = ax - half_w * f1
        xb1 = ax + half_w * f1
        d.polygon([(xa0, y0), (xa1, y0), (xb1, y1), (xb0, y1)], fill=col + (255,))
    # bright left edge, dim right edge
    d.line([(ax, ay), (x0, base_y)], fill=(255, 255, 255, 235), width=3)
    d.line([(ax, ay), (x1, base_y)], fill=(120, 140, 220, 160), width=2)
    d.line([(x0, base_y), (x1, base_y)], fill=(200, 210, 255, 120), width=2)


def draw_sigil(d, cx, cy, r, rot, color, alpha=255, width=3):
    """Glowing circular sigil: rings, spokes, ticks and a small triangle."""
    a = alpha
    col = color + (a,)
    dim = color + (max(40, a // 2),)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=width)
    d.ellipse([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72],
              outline=dim, width=2)
    d.ellipse([cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18],
              outline=col, width=2)
    for k in range(8):
        ang = rot + k * math.pi / 4
        x0 = cx + math.cos(ang) * r * 0.72
        y0 = cy + math.sin(ang) * r * 0.72
        x1 = cx + math.cos(ang) * r * 0.98
        y1 = cy + math.sin(ang) * r * 0.98
        d.line([x0, y0, x1, y1], fill=col, width=width)
    for k in range(24):
        ang = rot * 0.5 + k * math.pi / 12
        x0 = cx + math.cos(ang) * r * 1.04
        y0 = cy + math.sin(ang) * r * 1.04
        x1 = cx + math.cos(ang) * r * (1.14 if k % 3 == 0 else 1.08)
        y1 = cy + math.sin(ang) * r * (1.14 if k % 3 == 0 else 1.08)
        d.line([x0, y0, x1, y1], fill=dim, width=2)
    # triangle at the top
    tx, ty = cx, cy - r * 0.45
    s = r * 0.16
    d.polygon([(tx, ty - s), (tx + s * 0.9, ty + s), (tx - s * 0.9, ty + s)],
              outline=col, width=2)
    d.ellipse([cx - r * 0.05, cy - r * 0.05, cx + r * 0.05, cy + r * 0.05],
              fill=col)


# ---------------------------------------------------------------- traveller
def draw_traveller(layer, cx, base_y, s, pose="back", glow_color=CYAN,
                   rim_color=CYAN, radiant=False):
    """
    The hooded traveller, drawn as a stylised silhouette.
    cx, base_y: feet position. s: height in px. pose: back | face | kneel | reach.
    """
    d = ImageDraw.Draw(layer, "RGBA")
    cloak = (22, 14, 52)
    cloak_edge = (40, 26, 88)
    bob = 0

    if pose == "kneel":
        # wide cloak pooling on the ground, hood bowed low
        top_y = base_y - s * 0.62
        pts = [
            (cx - s * 0.30, base_y), (cx - s * 0.34, base_y - s * 0.10),
            (cx - s * 0.20, base_y - s * 0.42), (cx - s * 0.10, top_y + s * 0.06),
            (cx + s * 0.02, top_y), (cx + s * 0.12, top_y + s * 0.10),
            (cx + s * 0.22, base_y - s * 0.30), (cx + s * 0.33, base_y - s * 0.06),
            (cx + s * 0.30, base_y),
        ]
        d.polygon(pts, fill=cloak + (255,))
        d.polygon(pts, outline=cloak_edge + (255,))
        # hood: bowed dome
        d.ellipse([cx - s * 0.115, top_y - s * 0.10, cx + s * 0.115, top_y + s * 0.10],
                  fill=cloak + (255,))
        d.ellipse([cx - s * 0.115, top_y - s * 0.10, cx + s * 0.115, top_y + s * 0.10],
                  outline=cloak_edge + (255,))
        # raised arm toward the sky sigil
        d.line([cx + s * 0.10, top_y + s * 0.16, cx + s * 0.30, top_y - s * 0.16],
               fill=cloak + (255,), width=max(4, int(s * 0.035)))
        hand = (cx + s * 0.30, top_y - s * 0.16)
    else:
        top_y = base_y - s
        # cloak: shoulders to flared hem
        pts = [
            (cx - s * 0.155, base_y), (cx - s * 0.19, base_y - s * 0.08),
            (cx - s * 0.135, base_y - s * 0.55), (cx - s * 0.105, base_y - s * 0.80),
            (cx - s * 0.055, base_y - s * 0.92), (cx + s * 0.055, base_y - s * 0.92),
            (cx + s * 0.105, base_y - s * 0.80), (cx + s * 0.135, base_y - s * 0.55),
            (cx + s * 0.19, base_y - s * 0.08), (cx + s * 0.155, base_y),
        ]
        d.polygon(pts, fill=cloak + (255,))
        d.polygon(pts, outline=cloak_edge + (255,))
        # cloak folds
        for f in (-0.07, 0.0, 0.07):
            d.line([cx + s * f, base_y - s * 0.88, cx + s * f * 1.6, base_y - s * 0.06],
                   fill=(10, 7, 28, 200), width=max(2, int(s * 0.012)))
        # hood: a pointed hood polygon, wide at the shoulders, soft point on top
        hood_cy = top_y + s * 0.075
        hood_pts = [
            (cx - s * 0.115, hood_cy + s * 0.10),
            (cx - s * 0.105, hood_cy - s * 0.02),
            (cx - s * 0.055, hood_cy - s * 0.10),
            (cx + s * 0.005, hood_cy - s * 0.155),
            (cx + s * 0.065, hood_cy - s * 0.09),
            (cx + s * 0.105, hood_cy - s * 0.01),
            (cx + s * 0.115, hood_cy + s * 0.10),
            (cx, hood_cy + s * 0.125),
        ]
        d.polygon(hood_pts, fill=cloak + (255,))
        d.polygon(hood_pts, outline=cloak_edge + (255,))
        if pose == "face":
            # dark face opening, glowing eyes, brow sigil
            d.ellipse([cx - s * 0.075, hood_cy - s * 0.055, cx + s * 0.075, hood_cy + s * 0.075],
                      fill=(4, 2, 12, 255))
            for ex in (-0.032, 0.032):
                exx = cx + s * ex
                d.ellipse([exx - s * 0.011, hood_cy - s * 0.008,
                           exx + s * 0.011, hood_cy + s * 0.014],
                          fill=glow_color + (255,))
            # brow sigil: tiny triangle + dot
            d.polygon([(cx, hood_cy - s * 0.052), (cx + s * 0.014, hood_cy - s * 0.028),
                       (cx - s * 0.014, hood_cy - s * 0.028)], outline=glow_color + (255,))
        else:
            # back of hood: shadowed, no face
            d.ellipse([cx - s * 0.06, hood_cy - s * 0.05, cx + s * 0.06, hood_cy + s * 0.06],
                      fill=(6, 3, 16, 255))
        # staff (held right) with orb
        sx = cx + s * 0.24
        d.line([sx, base_y - s * 0.02, sx, top_y + s * 0.10],
               fill=(60, 44, 110, 255), width=max(3, int(s * 0.022)))
        orb = (sx, top_y + s * 0.06)
        # arm to staff
        d.line([cx + s * 0.10, base_y - s * 0.62, sx, base_y - s * 0.55],
               fill=cloak + (255,), width=max(4, int(s * 0.035)))
        if pose == "reach":
            # left arm raised toward the sky
            d.line([cx - s * 0.09, base_y - s * 0.62, cx - s * 0.34, base_y - s * 1.02],
                   fill=cloak + (255,), width=max(4, int(s * 0.035)))
            hand = (cx - s * 0.34, base_y - s * 1.02)
        else:
            hand = None
    # rim light along the lit cloak edge
    rim_pts = [(cx + s * 0.155, base_y), (cx + s * 0.19, base_y - s * 0.08),
               (cx + s * 0.135, base_y - s * 0.55), (cx + s * 0.105, base_y - s * 0.80),
               (cx + s * 0.055, base_y - s * 0.92)]
    if pose == "kneel":
        rim_pts = [(cx + s * 0.30, base_y), (cx + s * 0.33, base_y - s * 0.06),
                   (cx + s * 0.22, base_y - s * 0.30), (cx + s * 0.12, top_y + s * 0.10)]
    d.line(rim_pts, fill=rim_color + (200,), width=max(2, int(s * 0.014)))
    # faint magenta rim on the shadow side
    d.line([(cx - s * 0.155, base_y), (cx - s * 0.19, base_y - s * 0.08),
            (cx - s * 0.135, base_y - s * 0.55)], fill=MAGENTA + (110,),
           width=max(2, int(s * 0.010)))
    if radiant:
        # halo sigil behind the head
        halo_cy = (base_y - s) + s * 0.075 if pose != "kneel" else top_y
        d.ellipse([cx - s * 0.22, halo_cy - s * 0.22, cx + s * 0.22, halo_cy + s * 0.22],
                  outline=GOLD + (170,), width=3)
        d.ellipse([cx - s * 0.17, halo_cy - s * 0.17, cx + s * 0.17, halo_cy + s * 0.17],
                  outline=GOLD + (110,), width=2)
    return {"orb": (cx + s * 0.24, (base_y - s) + s * 0.06) if pose != "kneel" else None,
            "hand": hand, "top_y": (base_y - s) if pose != "kneel" else top_y}


# ---------------------------------------------------------------- shots
def shot_background(idx):
    """Pre-render one shot's static background at overscan size."""
    w, h = BW, BH
    if idx == 0:      # opening: ringed planet over a nebula sea
        bg = vgrad(w, h, [(0.0, (8, 4, 26)), (0.45, (58, 20, 96)),
                          (0.72, (140, 40, 120)), (1.0, (24, 8, 48))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 101, 26, [MAGENTA, PINK, (120, 60, 220), CYAN]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 201, 300, 12))
        bg = draw_planet(bg, int(w * 0.70), int(h * 0.26), 150,
                         (206, 170, 228), MAGENTA)
        bg = ridge(bg, int(h * 0.86), 90, 301, (14, 8, 36))
    elif idx == 1:    # twin moons, chrome ridge, floating pyramids
        bg = vgrad(w, h, [(0.0, (6, 10, 34)), (0.5, (44, 24, 96)),
                          (0.78, (150, 52, 130)), (1.0, (20, 8, 44))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 102, 22, [PINK, (90, 40, 200), CYAN]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 202, 280, 10))
        d = ImageDraw.Draw(bg, "RGBA")
        for mx, my, mr, col in ((int(w * 0.24), int(h * 0.20), 62, (235, 225, 255)),
                                (int(w * 0.42), int(h * 0.15), 40, (200, 210, 255))):
            bg = draw_planet(bg, mx, my, mr, col, (255, 255, 255), ring=False)
            d = ImageDraw.Draw(bg, "RGBA")
        for px, py, hw, bh in ((int(w * 0.16), int(h * 0.62), 46, 150),
                               (int(w * 0.78), int(h * 0.55), 60, 210),
                               (int(w * 0.60), int(h * 0.66), 34, 110)):
            chrome_pyramid(d, (px, py), py + bh, hw, (150, 170, 230))
        bg = ridge(bg, int(h * 0.88), 70, 302, (12, 8, 34))
    elif idx == 2:    # close-up: soft blurred nebula behind the traveller
        bg = vgrad(w, h, [(0.0, (16, 6, 44)), (0.5, (86, 30, 130)),
                          (1.0, (30, 10, 60))])
        neb = nebula_layer(w, h, 103, 30, [MAGENTA, CYAN, PINK, GOLD])
        neb = neb.filter(ImageFilter.GaussianBlur(40))
        bg = Image.alpha_composite(bg.convert("RGBA"), neb.convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 203, 200, 8))
        bg = ridge(bg, int(h * 0.94), 40, 303, (12, 8, 34))
    elif idx == 3:    # monolith field with sigils
        bg = vgrad(w, h, [(0.0, (8, 6, 30)), (0.5, (52, 22, 104)),
                          (0.8, (140, 46, 128)), (1.0, (18, 8, 40))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 104, 20, [(110, 50, 210), MAGENTA, CYAN]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 204, 260, 9))
        d = ImageDraw.Draw(bg, "RGBA")
        monos = [(0.10, 0.52, 70, 330), (0.30, 0.46, 58, 420), (0.52, 0.55, 76, 300),
                 (0.72, 0.48, 62, 380), (0.90, 0.56, 66, 280)]
        for fx, fy, hw, bh in monos:
            px, py = int(w * fx), int(h * fy)
            chrome_pyramid(d, (px, py), py + bh, hw, (140, 160, 225))
            draw_sigil(d, px, py + bh * 0.45, int(hw * 0.55), 0.3,
                       CYAN if fx < 0.5 else GOLD, alpha=235, width=3)
        bg = ridge(bg, int(h * 0.90), 60, 304, (12, 8, 34))
    elif idx == 4:    # the portal ring in the sky
        bg = vgrad(w, h, [(0.0, (10, 4, 30)), (0.45, (70, 24, 110)),
                          (0.75, (160, 50, 130)), (1.0, (22, 8, 46))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 105, 24, [CYAN, MAGENTA, (130, 70, 230)]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 205, 280, 10))
        d = ImageDraw.Draw(bg, "RGBA")
        # light beams from the ring down to the ridge
        cx, cy = int(w * 0.5), int(h * 0.34)
        for k in range(5):
            x0 = cx + (k - 2) * 46
            d.polygon([(x0 - 14, cy + 120), (x0 + 14, cy + 120),
                       (x0 + 60, int(h * 0.88)), (x0 - 60, int(h * 0.88))],
                      fill=(255, 200, 240, 26))
        bg = ridge(bg, int(h * 0.88), 80, 305, (14, 8, 36))
    elif idx == 5:    # crystal crossing
        bg = vgrad(w, h, [(0.0, (10, 6, 40)), (0.5, (60, 24, 120)),
                          (1.0, (16, 8, 44))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 106, 22, [(140, 60, 230), CYAN, PINK]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 206, 240, 9))
        d = ImageDraw.Draw(bg, "RGBA")
        crystals = [(0.12, 0.62, 74, 420, CYAN), (0.30, 0.70, 54, 300, TEAL),
                    (0.85, 0.58, 86, 460, MAGENTA), (0.68, 0.72, 50, 280, PINK)]
        for fx, fy, hw, bh, col in crystals:
            px, py = int(w * fx), int(h * fy)
            chrome_pyramid(d, (px, py), py + bh, hw, col)
            d.line([(px, py), (px - hw, py + bh)], fill=(255, 255, 255, 220), width=3)
        bg = ridge(bg, int(h * 0.92), 50, 306, (12, 8, 34))
    elif idx == 6:    # the sky mandala
        bg = vgrad(w, h, [(0.0, (12, 6, 36)), (0.45, (80, 28, 120)),
                          (0.78, (150, 52, 126)), (1.0, (20, 8, 44))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 107, 24, [GOLD, MAGENTA, (120, 60, 220)]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 207, 280, 10))
        d = ImageDraw.Draw(bg, "RGBA")
        cx, cy = int(w * 0.5), int(h * 0.30)
        # five thin light rays fanning down from the mandala, no solid block
        for k in range(5):
            x1 = cx + (k - 2) * 120
            d.line([cx, cy + 200, x1, int(h * 0.90)], fill=(255, 214, 130, 46), width=10)
            d.line([cx, cy + 200, x1, int(h * 0.90)], fill=(255, 240, 200, 60), width=3)
        bg = ridge(bg, int(h * 0.90), 70, 307, (12, 8, 34))
    else:             # closing bookend: same world as shot 1, traveller revealed
        bg = vgrad(w, h, [(0.0, (10, 5, 30)), (0.45, (66, 24, 104)),
                          (0.72, (150, 46, 124)), (1.0, (26, 9, 50))])
        bg = Image.alpha_composite(
            bg.convert("RGBA"),
            nebula_layer(w, h, 101, 26, [MAGENTA, PINK, (120, 60, 220), CYAN]).convert("RGBA"))
        bg = Image.alpha_composite(bg, star_field(w, h, 201, 300, 12))
        bg = draw_planet(bg, int(w * 0.70), int(h * 0.26), 150,
                         (206, 170, 228), GOLD)
        bg = ridge(bg, int(h * 0.86), 90, 301, (14, 8, 36))
    return bg.convert("RGB")


# ---------------------------------------------------------------- per-frame
def render_shot_frames(idx, bg, orb_glow, cyan_glow, gold_glow):
    """Yield (frame_index_within_shot, PIL image) for one shot."""
    n_frames = int(SHOT_LEN * FPS)
    d = ImageDraw.Draw
    for f in range(n_frames):
        t = f / FPS                       # seconds into the shot
        u = f / max(1, n_frames - 1)      # 0..1 through the shot
        # slow push-in + gentle drift
        zoom = 1.00 + 0.055 * u
        cw, ch = int(BW / zoom), int(BH / zoom)
        ox = int((BW - cw) * (0.5 + 0.08 * math.sin(u * 2.4 + idx)))
        oy = int((BH - ch) * (0.42 + 0.05 * math.cos(u * 1.8 + idx * 0.7)))
        frame = bg.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR)
        frame = frame.convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        bob = math.sin(t * 1.6 + idx) * 3.0
        tw = 0.75 + 0.25 * math.sin(t * 2.2 + idx * 1.3)

        if idx == 0:
            cx, base = int(W * 0.50), int(H * 0.88) + int(bob)
            info = draw_traveller(ov, cx, base, 560, "back", CYAN, CYAN)
            # staff orb glow
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((150, 150))
            ov.alpha_composite(g, (int(ox_ - 75), int(oy_ - 75)))
            # faint sigil on the ground before the traveller
            draw_sigil(od, cx, int(H * 0.90), 62, t * 0.25, CYAN, alpha=150, width=2)
        elif idx == 1:
            cx, base = int(W * 0.50) + int(26 * math.sin(u * 3.1)), int(H * 0.90) + int(bob)
            info = draw_traveller(ov, cx, base, 380, "back", CYAN, CYAN)
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((100, 100))
            ov.alpha_composite(g, (int(ox_ - 50), int(oy_ - 50)))
            # shooting star crossing the sky mid-shot
            if 0.25 < u < 0.62:
                p = (u - 0.25) / 0.37
                sx = int(W * (0.12 + p * 0.7))
                sy = int(H * (0.10 + p * 0.16))
                od.line([sx, sy, sx - 90, sy - 26], fill=(255, 255, 255, 220), width=2)
                ov.alpha_composite(glow_sprite(60, (255, 255, 255)).resize((60, 60)),
                                   (sx - 30, sy - 30))
        elif idx == 2:
            cx, base = int(W * 0.50), int(H * 0.97) + int(bob)
            info = draw_traveller(ov, cx, base, 880, "face", CYAN, CYAN)
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((130, 130))
            ov.alpha_composite(g, (int(ox_ - 65), int(oy_ - 65)))
            # faint halo sigil high behind the hood, clear of the face
            draw_sigil(od, cx, int(H * 0.13), 100, t * 0.12, GOLD, alpha=100, width=2)
        elif idx == 3:
            cx, base = int(W * 0.50) + int(30 * math.sin(u * 2.6)), int(H * 0.92) + int(bob)
            info = draw_traveller(ov, cx, base, 300, "back", CYAN, CYAN)
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((90, 90))
            ov.alpha_composite(g, (int(ox_ - 45), int(oy_ - 45)))
        elif idx == 4:
            cx, cy = int(W * 0.5), int(H * 0.30)
            r = 205 + 8 * math.sin(t * 1.1)
            draw_sigil(od, cx, cy, int(r), t * 0.35, CYAN, alpha=235, width=4)
            draw_sigil(od, cx, cy, int(r * 0.66), -t * 0.5, GOLD, alpha=200, width=3)
            g = cyan_glow.resize((420, 420))
            ov.alpha_composite(g, (cx - 210, cy - 210))
            bx, base = int(W * 0.50), int(H * 0.90) + int(bob)
            info = draw_traveller(ov, bx, base, 400, "reach", CYAN, CYAN)
            hx, hy = info["hand"]
            hg = gold_glow.resize((110, 110))
            ov.alpha_composite(hg, (int(hx - 55), int(hy - 55)))
            ox_, oy_ = info["orb"]
            og = orb_glow.resize((100, 100))
            ov.alpha_composite(og, (int(ox_ - 50), int(oy_ - 50)))
        elif idx == 5:
            # light bridge: a glowing path across the lower frame
            bx0, by0, bx1, by1 = int(W * 0.06), int(H * 0.90), int(W * 0.94), int(H * 0.80)
            od.line([bx0, by0, bx1, by1], fill=TEAL + (170,), width=4)
            od.line([bx0, by0, bx1, by1], fill=(255, 255, 255, 90), width=2)
            for k in range(9):
                x0 = int(bx0 + (bx1 - bx0) * k / 8)
                y0 = int(by0 + (by1 - by0) * k / 8)
                od.ellipse([x0 - 9, y0 - 5, x0 + 9, y0 + 5], fill=TEAL + (int(150 + 90 * tw),))
            cx, base = int(W * 0.50) + int(24 * math.sin(u * 2.8)), int(H * 0.88) + int(bob)
            info = draw_traveller(ov, cx, base, 360, "back", TEAL, TEAL)
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((100, 100))
            ov.alpha_composite(g, (int(ox_ - 50), int(oy_ - 50)))
        elif idx == 6:
            cx, cy = int(W * 0.5), int(H * 0.28)
            r = 240 + 6 * math.sin(t * 0.9)
            draw_sigil(od, cx, cy, int(r), t * 0.18, GOLD, alpha=235, width=4)
            draw_sigil(od, cx, cy, int(r * 0.7), -t * 0.3, CYAN, alpha=190, width=3)
            g = gold_glow.resize((380, 380))
            ov.alpha_composite(g, (cx - 190, cy - 190))
            bx, base = int(W * 0.50), int(H * 0.92)
            info = draw_traveller(ov, bx, base, 520, "kneel", GOLD, GOLD)
            hx, hy = info["hand"]
            hg = gold_glow.resize((170, 170))
            ov.alpha_composite(hg, (int(hx - 85), int(hy - 85)))
        else:
            cx, base = int(W * 0.50), int(H * 0.88) + int(bob)
            info = draw_traveller(ov, cx, base, 560, "face", GOLD, GOLD, radiant=True)
            ox_, oy_ = info["orb"]
            g = orb_glow.resize((230, 230))
            ov.alpha_composite(g, (int(ox_ - 115), int(oy_ - 115)))
            # constellation of the traveller: seven bright stars arc overhead
            for k in range(7):
                ang = math.pi * (0.15 + 0.7 * k / 6)
                sx = cx + int(300 * math.cos(ang))
                sy = int(H * 0.16) + int(120 * math.sin(ang))
                a = int(160 + 90 * math.sin(t * 1.4 + k))
                od.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 240, 200, a))
            draw_sigil(od, cx, int(H * 0.90), 62, -t * 0.2, GOLD, alpha=170, width=2)

        frame.alpha_composite(ov)
        yield f, frame.convert("RGB")


# ---------------------------------------------------------------- audio
def synth_audio(seconds, sr=44100):
    """Original synth-pad soundtrack: slow chord pads, bell arpeggio, shimmer."""
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros(n, dtype=np.float64)

    # chord pads: Am9 | Fmaj7 | Cmaj7 | Gadd9, 15 s each
    chords = [
        [110.00, 130.81, 164.81, 196.00, 246.94],   # A2 C3 E3 G3 B3
        [87.31, 110.00, 130.81, 164.81],            # F2 A2 C3 E3
        [130.81, 164.81, 196.00, 246.94],           # C3 E3 G3 B3
        [98.00, 123.47, 146.83, 220.00],            # G2 B2 D3 A3
    ]
    seg = n // 4
    for ci, freqs in enumerate(chords):
        s0, s1 = ci * seg, min(n, (ci + 1) * seg)
        tt = t[s0:s1]
        env = np.minimum(1.0, (tt - tt[0]) / 2.0) * np.minimum(
            1.0, (tt[-1] - tt) / 2.5 + 0.15)
        env = np.clip(env, 0, 1)
        pad = np.zeros(s1 - s0)
        for f0 in freqs:
            for det in (-0.996, 1.004):
                pad += np.sin(2 * np.pi * f0 * det * tt)
                pad += 0.4 * np.sin(2 * np.pi * f0 * 2.0 * det * tt)
                pad += 0.16 * np.sin(2 * np.pi * f0 * 3.01 * det * tt)
        pad *= 0.05 * env
        # slow breathing LFO
        pad *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * tt + ci)
        out[s0:s1] += pad

    # pentatonic bell arpeggio, one note every 0.5 s
    penta = [220.00, 261.63, 293.66, 329.63, 392.00, 440.00, 523.25]
    step = int(sr * 0.5)
    for k in range(int(seconds * 2)):
        f0 = penta[(k * 3 + 1) % len(penta)] * (2 if k % 16 >= 12 else 1)
        s0 = k * step
        s1 = min(n, s0 + int(sr * 1.6))
        tt = np.arange(s1 - s0) / sr
        bell = (np.sin(2 * np.pi * f0 * tt)
                + 0.5 * np.sin(2 * np.pi * f0 * 2.76 * tt)
                + 0.2 * np.sin(2 * np.pi * f0 * 5.4 * tt))
        bell *= np.exp(-tt * 2.6) * 0.16
        out[s0:s1] += bell

    # high shimmer cluster with slow tremolo
    shimmer = np.zeros(n)
    for f0 in (880.0, 1108.7, 1318.5):
        shimmer += np.sin(2 * np.pi * f0 * t)
    shimmer *= 0.012 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t))
    out += shimmer

    # soft wind bed: smoothed noise, slow swell
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n)
    kernel = np.ones(2048) / 2048.0
    wind = np.convolve(noise, kernel, mode="same")
    wind /= (np.max(np.abs(wind)) + 1e-9)
    out += wind * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 30.0 + 1.0))

    # gentle fade in/out, soft-clip, normalize, stereo (slight width)
    fade = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (seconds - t) / 2.0)
    out *= np.clip(fade, 0, 1)
    out = np.tanh(out * 1.4)
    out /= (np.max(np.abs(out)) + 1e-9)
    out *= 0.85
    left = out * 0.98
    right = np.roll(out, int(sr * 0.012)) * 0.98
    stereo = np.stack([left, right], axis=1)
    return (stereo * 32767).astype(np.int16)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--seconds", type=float, default=DURATION)
    ap.add_argument("--frames-dir", default=None,
                    help="keep PNG frames here (debugging only)")
    args = ap.parse_args()

    seconds = args.seconds
    total_frames = int(seconds * FPS)
    out_path = os.path.abspath(args.out)

    # audio first (fast, in memory)
    audio = synth_audio(seconds)
    wav_path = out_path + ".wav"
    import wave
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(audio.tobytes())

    orb_glow = glow_sprite(200, CYAN)
    cyan_glow = glow_sprite(200, CYAN)
    gold_glow = glow_sprite(200, GOLD)

    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", wav_path,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        "-preset", "medium", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        shot_bgs = [shot_background(i) for i in range(N_SHOTS)]
        frame_no = 0
        for idx in range(N_SHOTS):
            for f, frame in render_shot_frames(idx, shot_bgs[idx],
                                               orb_glow, cyan_glow, gold_glow):
                if frame_no >= total_frames:
                    break
                proc.stdin.write(frame.tobytes())
                if args.frames_dir:
                    os.makedirs(args.frames_dir, exist_ok=True)
                    if frame_no % 24 == 0:
                        frame.save(os.path.join(args.frames_dir, f"f{frame_no:04d}.png"))
                frame_no += 1
                if frame_no % 240 == 0:
                    print(f"  {frame_no}/{total_frames} frames", flush=True)
            if frame_no >= total_frames:
                break
    finally:
        proc.stdin.close()
        proc.wait()
    os.remove(wav_path)
    if proc.returncode != 0:
        print("ffmpeg failed", file=sys.stderr)
        sys.exit(1)
    print(out_path)


if __name__ == "__main__":
    main()
