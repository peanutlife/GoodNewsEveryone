"""Share cards: a story's drawing, headline and why-it's-good line as a PNG.

Two shapes:
  og  1200x630   link previews (WhatsApp, iMessage, X, Facebook, Slack...)
  sq  1080x1080  a square to post on Instagram

Drawn with Pillow from our own PNG renders of the section drawings
(static/illustrations/png, made from the SVGs) and the site's fonts (OFL,
static/fonts). Nothing is fetched from a publisher, so a card can never
hotlink or leak a reader's IP.
"""
from __future__ import annotations

import io
import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from src.images import section_art_path

STATIC = os.path.join(os.path.dirname(__file__), "static")
FONT_DISPLAY = os.path.join(STATIC, "fonts", "Fredoka.ttf")
FONT_BODY = os.path.join(STATIC, "fonts", "NunitoSans.ttf")

PAPER = (251, 247, 241)
INK = (31, 42, 36)
INK_2 = (62, 74, 67)
ACCENT = (178, 100, 26)
STRIP = (255, 233, 168)
TAG_BG = (243, 238, 230)

SIZES = {"og": (1200, 630), "sq": (1080, 1080)}


@lru_cache(maxsize=16)
def _font(path: str, size: int, weight: str) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:  # noqa: BLE001  (a static font or an older FreeType: keep the default instance)
        pass
    return f


def _art(section: str | None, key) -> Image.Image:
    svg = section_art_path(section, key)                       # /static/illustrations/nature-2.svg
    name = os.path.basename(svg).rsplit(".", 1)[0] + ".png"
    path = os.path.join(STATIC, "illustrations", "png", name)
    if not os.path.exists(path):
        path = os.path.join(STATIC, "illustrations", "png", "progress.png")
    return Image.open(path).convert("RGB")


def _cover(img: Image.Image, w: int, h: int) -> Image.Image:
    """Scale and centre-crop to exactly w x h."""
    scale = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int, max_lines: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
        if len(lines) == max_lines:
            break
    if line and len(lines) < max_lines:
        lines.append(line)
    used = " ".join(lines)
    if len(used) < len(" ".join(words)):                       # ran out of room: end on an ellipsis
        last = lines[-1]
        while last and draw.textlength(last + "…", font=font) > max_w:
            last = last.rsplit(" ", 1)[0] if " " in last else last[:-1]
        lines[-1] = last.rstrip(",.;:") + "…"
    return lines


def _fit_headline(draw, text, max_w, sizes, max_lines):
    """Largest headline size that fits in max_lines."""
    for size in sizes:
        font = _font(FONT_DISPLAY, size, "SemiBold")
        lines = _wrap(draw, text, font, max_w, max_lines)
        if not lines[-1].endswith("…"):
            return font, lines
    return font, lines


def _footer(draw, img, x, y, w, h, small):
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=STRIP)
    f1 = _font(FONT_DISPLAY, 34 if not small else 30, "SemiBold")
    f2 = _font(FONT_BODY, 24 if not small else 22, "Regular")
    cy = y + h // 2
    draw.text((x + 34, cy), "peanutlife.com", font=f1, fill=INK, anchor="lm")
    tx = x + 34 + draw.textlength("peanutlife.com", font=f1) + 18
    draw.text((tx, cy), "· good news, every morning", font=f2, fill=INK_2, anchor="lm")


def render(*, headline: str, why: str | None, section: str | None, section_name: str, key, shape: str = "og") -> bytes:
    w, h = SIZES.get(shape, SIZES["og"])
    img = Image.new("RGB", (w, h), PAPER)
    draw = ImageDraw.Draw(img)
    tag = f"{section_name} · Good news"
    tag_font = _font(FONT_DISPLAY, 26, "Medium")

    if shape == "sq":
        art_h = 470
        img.paste(_cover(_art(section, key), w, art_h), (0, 0))
        pad, y = 64, art_h + 40
        tw = draw.textlength(tag, font=tag_font)
        draw.rounded_rectangle((pad, y, pad + tw + 40, y + 50), radius=25, fill=TAG_BG)
        draw.text((pad + 20, y + 25), tag, font=tag_font, fill=ACCENT, anchor="lm")
        y += 76
        font, lines = _fit_headline(draw, headline, w - 2 * pad, (66, 60, 54, 48), 3)
        for line in lines:
            draw.text((pad, y), line, font=font, fill=INK)
            y += int(font.size * 1.12)
        if why:
            y += 12
            wf = _font(FONT_BODY, 30, "SemiBold")
            for line in _wrap(draw, "Why it's good news: " + why, wf, w - 2 * pad, 2 if len(lines) == 3 else 3):
                draw.text((pad, y), line, font=wf, fill=ACCENT)
                y += 40
        _footer(draw, img, pad, h - 64 - 76, w - 2 * pad, 76, small=False)
    else:
        art_w = 520
        img.paste(_cover(_art(section, key), art_w, h), (0, 0))
        x, pad_r, y = art_w + 52, 52, 64
        tw = draw.textlength(tag, font=tag_font)
        draw.rounded_rectangle((x, y, x + tw + 40, y + 50), radius=25, fill=TAG_BG)
        draw.text((x + 20, y + 25), tag, font=tag_font, fill=ACCENT, anchor="lm")
        y += 78
        max_w = w - x - pad_r
        font, lines = _fit_headline(draw, headline, max_w, (56, 50, 45, 40), 4)
        for line in lines:
            draw.text((x, y), line, font=font, fill=INK)
            y += int(font.size * 1.13)
        if why and len(lines) <= 3:
            y += 10
            wf = _font(FONT_BODY, 26, "SemiBold")
            for line in _wrap(draw, "Why it's good news: " + why, wf, max_w, 2 if len(lines) == 3 else 3):
                draw.text((x, y), line, font=wf, fill=ACCENT)
                y += 35
        _footer(draw, img, x, h - 52 - 68, max_w, 68, small=True)

    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


@lru_cache(maxsize=512)
def render_cached(headline: str, why: str | None, section: str | None, section_name: str, key, shape: str) -> bytes:
    return render(headline=headline, why=why, section=section, section_name=section_name, key=key, shape=shape)
