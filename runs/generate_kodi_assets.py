#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate original geometric icon.png (512x512) and fanart.jpg (1280x720) for Kodi add-on."""

import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON_DIR = os.path.join(ROOT, 'kodi', 'plugin.video.tv.pdc')


def _draw_dartboard(draw, cx, cy, radius, alpha_scale=1.0):
    # Outer matte charcoal ring
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(18, 22, 30))
    r_double_out = radius * 0.84
    r_double_in = radius * 0.76
    r_triple_out = radius * 0.54
    r_triple_in = radius * 0.46
    r_outer_bull = radius * 0.14
    r_bull = radius * 0.065

    for idx in range(20):
        a0 = -99 + idx * 18
        a1 = a0 + 18
        dark = (idx % 2 == 0)
        base_col = (24, 28, 36) if dark else (238, 232, 214)
        ring_col = (214, 34, 42) if dark else (22, 148, 74)
        if alpha_scale < 1.0:
            base_col = tuple(int(c * alpha_scale + 14 * (1 - alpha_scale)) for c in base_col)
            ring_col = tuple(int(c * alpha_scale + 14 * (1 - alpha_scale)) for c in ring_col)
        # Double ring
        draw.pieslice((cx - r_double_out, cy - r_double_out, cx + r_double_out, cy + r_double_out), a0, a1, fill=ring_col)
        # Outer single
        draw.pieslice((cx - r_double_in, cy - r_double_in, cx + r_double_in, cy + r_double_in), a0, a1, fill=base_col)
        # Triple ring
        draw.pieslice((cx - r_triple_out, cy - r_triple_out, cx + r_triple_out, cy + r_triple_out), a0, a1, fill=ring_col)
        # Inner single
        draw.pieslice((cx - r_triple_in, cy - r_triple_in, cx + r_triple_in, cy + r_triple_in), a0, a1, fill=base_col)

    # Metallic spider wires
    wire_col = (180, 188, 198) if alpha_scale == 1.0 else (60, 68, 80)
    for idx in range(20):
        ang = math.radians(-99 + idx * 18)
        x1 = cx + math.cos(ang) * r_outer_bull
        y1 = cy + math.sin(ang) * r_outer_bull
        x2 = cx + math.cos(ang) * r_double_out
        y2 = cy + math.sin(ang) * r_double_out
        draw.line((x1, y1, x2, y2), fill=wire_col, width=2)
    for r in (r_double_out, r_double_in, r_triple_out, r_triple_in):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=wire_col, width=2)

    # Bulls
    outer_bull_col = (22, 148, 74) if alpha_scale == 1.0 else (18, 80, 46)
    bull_col = (214, 34, 42) if alpha_scale == 1.0 else (120, 26, 32)
    draw.ellipse((cx - r_outer_bull, cy - r_outer_bull, cx + r_outer_bull, cy + r_outer_bull), fill=outer_bull_col, outline=wire_col, width=2)
    draw.ellipse((cx - r_bull, cy - r_bull, cx + r_bull, cy + r_bull), fill=bull_col, outline=wire_col, width=2)


def _load_font(size):
    for path in (
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ):
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')


def _load_thin_font(size):
    """Vendored DejaVu Sans ExtraLight (free licence, see runs/fonts/LICENSE-DejaVu)."""
    for path in (
        os.path.join(FONTS_DIR, 'DejaVuSans-ExtraLight.ttf'),
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf',
    ):
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    raise RuntimeError('DejaVuSans-ExtraLight.ttf not found (expected in runs/fonts/)')


def _ink_span(text, font, gap, x0=0.0):
    """Render tracked text on a scratch mask and return its (ink_left, ink_right) in pixels."""
    probe = Image.new('L', (2048, 256), 0)
    pd = ImageDraw.Draw(probe)
    x = float(x0)
    for ch in text:
        pd.text((round(x), 64), ch, fill=255, font=font)
        x += pd.textlength(ch, font=font) + gap
    box = probe.getbbox()
    return box[0], box[2]


def _draw_tracked(draw, text, font, left, top, width, fill):
    """Draw text with even letter spacing so its visible ink spans exactly `width` px from `left`."""
    gap = 0.0
    for _ in range(4):  # converge on the gap that gives the requested ink width
        l, r = _ink_span(text, font, gap, x0=100)
        gap += (width - (r - l)) / float(len(text) - 1)
    l, r = _ink_span(text, font, gap, x0=100)
    x = float(left) - (l - 100)
    for ch in text:
        draw.text((round(x), top), ch, fill=fill, font=font)
        x += draw.textlength(ch, font=font) + gap


def make_icon():
    size = 512
    img = Image.new('RGBA', (size, size), (12, 18, 30, 255))
    draw = ImageDraw.Draw(img)
    # Subtle radial-like accent frame
    draw.rounded_rectangle((12, 12, size - 12, size - 12), radius=56, fill=(16, 24, 40), outline=(218, 165, 32), width=6)
    _draw_dartboard(draw, size // 2, 212, 155, alpha_scale=1.0)
    # Clean bottom banner: "PDC.tv" with a thin, centred "UNOFFICIAL ADD-ON" line underneath
    top, bottom = 376, 480
    draw.rounded_rectangle((46, top, size - 46, bottom), radius=18, fill=(10, 15, 26), outline=(218, 165, 32), width=3)
    font = _load_font(54)
    text = 'PDC.tv'
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    left = (size - tw) // 2
    title_top = top + 17
    draw.text((left - bbox[0], title_top - bbox[1]), text, fill=(248, 250, 252), font=font)
    sub_font = _load_thin_font(21)
    sub = 'UNOFFICIAL ADD-ON'
    sb = draw.textbbox((0, 0), sub, font=sub_font)
    sub_top = title_top + (bbox[3] - bbox[1]) + 12
    s_l, s_r = _ink_span(sub, sub_font, 3.0, x0=100)  # light letter spacing, centred
    sub_w = s_r - s_l
    _draw_tracked(draw, sub, sub_font, (size - sub_w) / 2.0, sub_top - sb[1], sub_w, (226, 232, 240))
    out = os.path.join(ADDON_DIR, 'icon.png')
    img.save(out, 'PNG')
    return out


def make_fanart():
    w, h = 1280, 720
    img = Image.new('RGB', (w, h), (11, 16, 28))
    draw = ImageDraw.Draw(img)
    # Subtle gradient bands
    for y in range(h):
        t = y / float(h)
        r = int(10 + 14 * (1 - t))
        g = int(16 + 20 * (1 - t))
        b = int(30 + 26 * (1 - t))
        draw.line((0, y, w, y), fill=(r, g, b))
    # Subtle watermark dartboard on the right
    _draw_dartboard(draw, 980, 360, 310, alpha_scale=0.35)
    # Left gold accent bar
    draw.rectangle((86, 230, 96, 490), fill=(218, 165, 32))
    font_big = _load_font(84)
    font_sub = _load_font(30)
    font_thin = _load_thin_font(27)
    title = 'PDC.tv'
    title_pos = (126, 262)
    draw.text(title_pos, title, fill=(244, 247, 252), font=font_big)
    # Thin "UNOFFICIAL ADD-ON" line exactly as wide as the "PDC.tv" ink, right under it
    t_l, t_r = _ink_span(title, font_big, 0.0, x0=100)
    tb = draw.textbbox(title_pos, title, font=font_big)
    sub = 'UNOFFICIAL ADD-ON'
    sb = draw.textbbox((0, 0), sub, font=font_thin)
    sub_top = tb[3] + 16
    _draw_tracked(draw, sub, font_thin, title_pos[0] + (t_l - 100), sub_top - sb[1], t_r - t_l, (226, 232, 240))
    draw.text((130, sub_top + (sb[3] - sb[1]) + 30), 'DARTS ARCHIVE  |  LIVE  |  HIGHLIGHTS',
              fill=(195, 206, 222), font=font_sub)
    out = os.path.join(ADDON_DIR, 'fanart.jpg')
    img.save(out, 'JPEG', quality=90)
    return out


if __name__ == '__main__':
    print('Generated:', make_icon())
    print('Generated:', make_fanart())
