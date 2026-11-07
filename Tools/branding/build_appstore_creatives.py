#!/usr/bin/env python3
"""Build the App Store "Header and Search Results" creatives (iOS 27+), 2.0 look.

  header.png          3840×1646 (21:9)  product page header: mood, one idea, no UI
  search-results.png  3840×2560 (3:2)   search card: say what the app does, show the real UI

Matches the seperate-main restyle: near-black page (luminaSurface), graphite
cards, pastel accents (Color.pastel*), Manrope headings. Both are flat RGB
(App Store Connect rejects alpha). Apple crops each placement differently per
device, so everything important sits in the centre band.

Usage (from the repo root):
    python3 Tools/branding/build_appstore_creatives.py \
        --shots "App Screenshots" --out Branding/appstore
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FONTS = os.path.join(REPO, "Breath - Relax & Stretch", "Resources", "Fonts")

# LuminaTheme.swift, dark values.
INK = (10, 10, 11)          # luminaSurface
GRAPHITE = (38, 38, 42)     # luminaContainer — phone bezel
PAPER = (245, 245, 247)     # luminaOnSurface
MUTED = (142, 142, 147)     # luminaOnSurfaceVariant
YELLOW = (0xF4, 0xDC, 0x6C)
PEACH = (0xF5, 0xC0, 0x9A)
PINK = (0xF4, 0xB8, 0xD7)
LAVENDER = (0xD4, 0xC6, 0xF0)
BLUE = (0xBE, 0xD0, 0xF1)
MINT = (0xB9, 0xDE, 0xC6)
RING_ORDER = [YELLOW, PEACH, PINK, LAVENDER, BLUE, MINT]
TEXT_GRADIENT = [YELLOW, PEACH, PINK, LAVENDER]

HEADLINE = ["Breathe in.", "Dial down."]
KICKER = "BREATHE  ·  STRETCH  ·  RELAX"
SEARCH_HEAD = ["Tell it what’s tight.", "Get a routine in seconds."]
# left, centre (hero), right — files in --shots
SEARCH_SHOTS = ["01-today.png", "12-ask-full-screen.png", "03-breathe.png"]


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONTS, f"ManropeExtraLight-{weight}.ttf"), size)


def glow(img, xy, radius, colour, strength):
    """Soft radial wash of one pastel (stacked discs at 1/8 scale, then blurred)."""
    w, h = img.size
    small = Image.new("L", (w // 8, h // 8), 0)
    d = ImageDraw.Draw(small)
    gx, gy, r = xy[0] / 8, xy[1] / 8, radius / 8
    for i in range(60, 0, -1):
        rr = r * i / 60
        d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], fill=int(strength * (1 - i / 60) ** 1.8))
    mask = small.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(30))
    img.paste(Image.new("RGB", (w, h), colour), (0, 0), mask)


def rings(img, cx, cy, radii, width, alpha):
    """Concentric breathing rings cycling through the pastels, fading outward."""
    for i, r in enumerate(radii):
        layer = Image.new("L", img.size, 0)
        a = int(alpha * (1 - i / len(radii)) ** 1.2)
        ImageDraw.Draw(layer).ellipse([cx - r, cy - r, cx + r, cy + r], outline=a, width=width)
        layer = layer.filter(ImageFilter.GaussianBlur(1.5))
        img.paste(Image.new("RGB", img.size, RING_ORDER[i % len(RING_ORDER)]), (0, 0), layer)


def h_gradient(w, h, stops):
    """Left→right gradient through evenly spaced colour stops."""
    g = Image.new("RGB", (w, 1))
    n = len(stops) - 1
    for x in range(w):
        t = x / max(w - 1, 1) * n
        k = min(int(t), n - 1)
        f = t - k
        g.putpixel((x, 0), tuple(int(stops[k][c] + (stops[k + 1][c] - stops[k][c]) * f) for c in range(3)))
    return g.resize((w, h))


def text_centre(img, cx, y, text, fnt, fill, tracking=0):
    """Draw text centred on cx with its top at y; fill is a colour or a list of gradient stops."""
    d = ImageDraw.Draw(img)
    if tracking:
        widths = [d.textlength(ch, font=fnt) for ch in text]
        x = cx - (sum(widths) + tracking * (len(text) - 1)) / 2
        for ch, cw in zip(text, widths):
            d.text((x, y), ch, font=fnt, fill=fill)
            x += cw + tracking
        return
    box = d.textbbox((0, 0), text, font=fnt)
    x = cx - (box[2] - box[0]) / 2 - box[0]
    if isinstance(fill, list):
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).text((x, y), text, font=fnt, fill=255)
        bb = mask.getbbox()
        grad = Image.new("RGB", img.size)
        grad.paste(h_gradient(bb[2] - bb[0], bb[3] - bb[1], fill), bb[:2])
        img.paste(grad, (0, 0), mask)
    else:
        d.text((x, y), text, font=fnt, fill=fill)


def header():
    W, H = 3840, 1646
    cx, cy = W // 2, int(H * 0.5)
    img = Image.new("RGB", (W, H), INK)
    glow(img, (cx - 700, cy), 1300, LAVENDER, 34)
    glow(img, (cx + 700, cy), 1300, PEACH, 30)
    rings(img, cx, cy, [480 + i * 150 for i in range(10)], 4, 110)
    # Darken the middle so the headline reads cleanly over the rings.
    glow(img, (cx, cy), 1050, INK, 200)

    head = font("ExtraBold", 250)
    kick = font("Bold", 60)
    line_h = 300
    top = cy - line_h - 10
    text_centre(img, cx, top - 150, KICKER, kick, MUTED, tracking=16)
    text_centre(img, cx, top, HEADLINE[0], head, PAPER)
    text_centre(img, cx, top + line_h, HEADLINE[1], head, TEXT_GRADIENT)
    return img


def phone(shot_path, height):
    """A screenshot in a thin graphite bezel with rounded corners, as tile + mask."""
    shot = Image.open(shot_path).convert("RGB")
    sw = round(shot.width * height / shot.height)
    shot = shot.resize((sw, height), Image.LANCZOS)
    bez = round(height * 0.012)
    W, H = sw + 2 * bez, height + 2 * bez
    tile = Image.new("RGB", (W, H), GRAPHITE)
    inner = Image.new("L", (sw, height), 0)
    ImageDraw.Draw(inner).rounded_rectangle([0, 0, sw - 1, height - 1], radius=round(sw * 0.13), fill=255)
    tile.paste(shot, (bez, bez), inner)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=round(sw * 0.13) + bez, fill=255)
    return tile, mask


def place(img, tile, mask, x, y, halo_colour):
    """Pastel halo behind the phone (a black drop shadow would vanish on Ink)."""
    halo = Image.new("L", img.size, 0)
    halo.paste(mask.point(lambda v: v * 0.22), (x, y + 30))
    halo = halo.filter(ImageFilter.GaussianBlur(80))
    img.paste(Image.new("RGB", img.size, halo_colour), (0, 0), halo)
    img.paste(tile, (x, y), mask)


def search(shots):
    W, H = 3840, 2560
    cx = W // 2
    img = Image.new("RGB", (W, H), INK)
    glow(img, (cx, int(H * 0.85)), 1900, LAVENDER, 40)

    head = font("ExtraBold", 180)
    text_centre(img, cx, 150, SEARCH_HEAD[0], head, PAPER)
    text_centre(img, cx, 150 + 225, SEARCH_HEAD[1], head, TEXT_GRADIENT)

    side_h, hero_h = 1880, 2120
    left, lm = phone(os.path.join(shots, SEARCH_SHOTS[0]), side_h)
    hero, hm = phone(os.path.join(shots, SEARCH_SHOTS[1]), hero_h)
    right, rm = phone(os.path.join(shots, SEARCH_SHOTS[2]), side_h)
    gap = 110
    place(img, left, lm, cx - hero.width // 2 - gap - left.width, 900, YELLOW)
    place(img, right, rm, cx + hero.width // 2 + gap, 900, MINT)
    place(img, hero, hm, cx - hero.width // 2, 720, LAVENDER)  # bleeds off the bottom on purpose
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for name, im in (("header.png", header()), ("search-results.png", search(a.shots))):
        assert im.mode == "RGB"
        im.save(os.path.join(a.out, name), optimize=True)
        print(name, im.size)


if __name__ == "__main__":
    main()
