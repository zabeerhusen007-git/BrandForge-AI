"""Stage 4: Pillow Image Processing — transparency extraction, previews, typography lockups, and Brand Kit ZIP."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .config import ASSETS_DIR

FONT_CANDIDATES: dict[str, list[str]] = {
    "sans": [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "bold": [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "display": [
        "C:/Windows/Fonts/seguisb.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ],
    "serif": [
        "C:/Windows/Fonts/georgiab.ttf",
        "C:/Windows/Fonts/timesbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ],
    "mono": [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    ],
}


def find_system_font(style: str = "sans") -> str | None:
    """Locate a reliable TrueType font file on the host OS."""
    for path in FONT_CANDIDATES.get(style, []) + FONT_CANDIDATES["sans"]:
        if Path(path).exists():
            return path
    return None


def _load_font(style: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = find_system_font(style)
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def extract_transparent_symbol(img: Image.Image, target_size: int = 1024) -> Image.Image:
    """Remove uniform white/near-white studio backgrounds from diffusion outputs cleanly."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.load()

    # Sample corners to check if the image already has transparency or a solid light backdrop
    corners = [pixels[0, 0], pixels[w - 1, 0], pixels[0, h - 1], pixels[w - 1, h - 1]]
    if any(c[3] < 200 for c in corners):
        return rgba.resize((target_size, target_size), Image.Resampling.LANCZOS)

    avg_r = sum(c[0] for c in corners) // 4
    avg_g = sum(c[1] for c in corners) // 4
    avg_b = sum(c[2] for c in corners) // 4

    # Only knock out uniform near-white or very uniform corner backgrounds
    if avg_r > 230 and avg_g > 230 and avg_b > 230:
        for y in range(h):
            for x in range(w):
                r, g, b, a = pixels[x, y]
                dist = abs(r - avg_r) + abs(g - avg_g) + abs(b - avg_b)
                if dist < 24:
                    pixels[x, y] = (r, g, b, 0)
                elif dist < 54:
                    alpha = int(((dist - 24) / 30.0) * a)
                    pixels[x, y] = (r, g, b, alpha)

    return rgba.resize((target_size, target_size), Image.Resampling.LANCZOS)


def save_concept_assets(
    project_id: str, concept_id: str, icon_rgba: Image.Image
) -> tuple[str, str, str]:
    """Save icon-only transparent PNG plus light and dark preview PNGs."""
    folder = ASSETS_DIR / project_id
    folder.mkdir(parents=True, exist_ok=True)

    icon_file = f"{concept_id}_icon.png"
    light_file = f"{concept_id}_light.png"
    dark_file = f"{concept_id}_dark.png"

    icon_path = folder / icon_file
    light_path = folder / light_file
    dark_path = folder / dark_file

    icon_rgba.save(icon_path, format="PNG")

    # Preview renders at 640x640 with subtle padding
    preview_size = 640
    icon_scaled = icon_rgba.resize((460, 460), Image.Resampling.LANCZOS)

    light_bg = Image.new("RGBA", (preview_size, preview_size), (248, 250, 252, 255))
    light_bg.alpha_composite(icon_scaled, (90, 90))
    light_bg.convert("RGB").save(light_path, format="PNG", optimize=True)

    dark_bg = Image.new("RGBA", (preview_size, preview_size), (15, 23, 42, 255))
    dark_bg.alpha_composite(icon_scaled, (90, 90))
    dark_bg.convert("RGB").save(dark_path, format="PNG", optimize=True)

    return (
        f"{project_id}/{icon_file}",
        f"{project_id}/{light_file}",
        f"{project_id}/{dark_file}",
    )


def _draw_spaced_text(
    draw: ImageDraw.ImageDraw,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
    letter_spacing: int,
    anchor_center: bool = False,
) -> tuple[float, float]:
    """Draw text with custom letter-spacing and return (width, height)."""
    if not text:
        return 0.0, 0.0
    char_widths = []
    max_h = 0
    for ch in text:
        bbox = draw.textbbox((0, 0), ch, font=font)
        char_widths.append(max(1, bbox[2] - bbox[0]))
        max_h = max(max_h, bbox[3] - bbox[1])

    total_w = sum(char_widths) + letter_spacing * max(0, len(text) - 1)
    x = pos[0] - (total_w / 2.0 if anchor_center else 0.0)
    y = pos[1] - (max_h / 2.0 if anchor_center else 0.0)

    for idx, ch in enumerate(text):
        draw.text((x, y), ch, font=font, fill=fill)
        x += char_widths[idx] + letter_spacing
    return float(total_w), float(max_h)


def compose_lockup_png(
    concept: dict[str, Any],
    variant: str,
    background: str,
    brand_name: str,
    tagline: str,
    font_family: str,
    font_size: int,
    letter_spacing: int,
    text_color: str | None,
    size: int = 1024,
) -> bytes:
    """Compose a high-resolution PNG export (icon-only, horizontal, or stacked lockup)."""
    icon_full_path = ASSETS_DIR / concept["icon_path"]
    icon = Image.open(icon_full_path).convert("RGBA")

    if background == "transparent":
        bg_rgba = (0, 0, 0, 0)
        default_text = (15, 23, 42, 255)
    elif background == "dark":
        bg_rgba = (11, 17, 32, 255)
        default_text = (248, 250, 252, 255)
    elif background == "brand":
        r, g, b = _hex_to_rgb(concept["primary_color"])
        bg_rgba = (r, g, b, 255)
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        default_text = (15, 23, 42, 255) if luminance > 165 else (255, 255, 255, 255)
    else:  # light
        bg_rgba = (248, 250, 252, 255)
        default_text = (15, 23, 42, 255)

    if text_color and text_color.startswith("#") and len(text_color) in (4, 7):
        tr, tg, tb = _hex_to_rgb(text_color)
        txt_rgba = (tr, tg, tb, 255)
    else:
        txt_rgba = default_text

    sub_rgba = (txt_rgba[0], txt_rgba[1], txt_rgba[2], 185)
    scale = size / 1024.0

    if variant == "icon_only":
        canvas = Image.new("RGBA", (size, size), bg_rgba)
        pad = int(size * 0.12)
        sym = icon.resize((size - pad * 2, size - pad * 2), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sym, (pad, pad))
    elif variant == "horizontal":
        w = int(size * 1.65)
        h = int(size * 0.75)
        canvas = Image.new("RGBA", (w, h), bg_rgba)
        draw = ImageDraw.Draw(canvas, "RGBA")

        sym_size = int(h * 0.56)
        sym = icon.resize((sym_size, sym_size), Image.Resampling.LANCZOS)

        main_font = _load_font(font_family, max(16, int(font_size * scale)))
        tag_font = _load_font("sans", max(12, int(font_size * 0.34 * scale)))
        spaced = int(letter_spacing * scale)

        # Measure text width to center entire horizontal lockup
        tmp_w, tmp_h = _draw_spaced_text(
            ImageDraw.Draw(Image.new("RGBA", (10, 10))),
            (0, 0),
            brand_name,
            main_font,
            txt_rgba,
            spaced,
        )
        gap = int(56 * scale)
        group_w = sym_size + gap + tmp_w
        start_x = max(int(48 * scale), int((w - group_w) / 2))
        sym_y = int((h - sym_size) / 2)
        canvas.alpha_composite(sym, (start_x, sym_y))

        text_x = start_x + sym_size + gap
        if tagline.strip():
            text_y = int(h / 2 - tmp_h * 0.72)
            _draw_spaced_text(draw, (text_x, text_y), brand_name, main_font, txt_rgba, spaced)
            _draw_spaced_text(
                draw,
                (text_x + 2, text_y + tmp_h + int(22 * scale)),
                tagline.strip(),
                tag_font,
                sub_rgba,
                max(1, spaced // 2),
            )
        else:
            text_y = int((h - tmp_h) / 2 - 4 * scale)
            _draw_spaced_text(draw, (text_x, text_y), brand_name, main_font, txt_rgba, spaced)
    else:  # stacked
        canvas = Image.new("RGBA", (size, size), bg_rgba)
        draw = ImageDraw.Draw(canvas, "RGBA")
        sym_size = int(size * 0.44)
        sym = icon.resize((sym_size, sym_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(sym, ((size - sym_size) // 2, int(size * 0.14)))

        main_font = _load_font(font_family, max(16, int(font_size * scale)))
        tag_font = _load_font("sans", max(12, int(font_size * 0.32 * scale)))
        spaced = int(letter_spacing * scale)

        _, th = _draw_spaced_text(
            draw,
            (size / 2.0, size * 0.70),
            brand_name,
            main_font,
            txt_rgba,
            spaced,
            anchor_center=True,
        )
        if tagline.strip():
            _draw_spaced_text(
                draw,
                (size / 2.0, size * 0.70 + th * 0.85 + 24 * scale),
                tagline.strip(),
                tag_font,
                sub_rgba,
                max(1, spaced // 2),
                anchor_center=True,
            )

    out = io.BytesIO()
    if background == "transparent":
        canvas.save(out, format="PNG")
    else:
        canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()


def build_brand_kit_zip(
    project: dict[str, Any], concept: dict[str, Any], brand_name: str, tagline: str
) -> bytes:
    """Package icon PNG, light/dark lockups, SVG (if generated), and metadata into a ZIP."""
    buf = io.BytesIO()
    typo = concept.get("typography_style", "sans")
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        icon_bytes = compose_lockup_png(
            concept, "icon_only", "transparent", brand_name, tagline, typo, 72, 2, None, 1024
        )
        light_bytes = compose_lockup_png(
            concept, "horizontal", "light", brand_name, tagline, typo, 72, 2, None, 1024
        )
        dark_bytes = compose_lockup_png(
            concept, "horizontal", "dark", brand_name, tagline, typo, 72, 2, None, 1024
        )
        stacked_bytes = compose_lockup_png(
            concept, "stacked", "light", brand_name, tagline, typo, 68, 2, None, 1024
        )

        zf.writestr("01_icon_transparent_1024.png", icon_bytes)
        zf.writestr("02_lockup_horizontal_light.png", light_bytes)
        zf.writestr("03_lockup_horizontal_dark.png", dark_bytes)
        zf.writestr("04_lockup_stacked_light.png", stacked_bytes)

        if concept.get("svg_markup"):
            zf.writestr("05_symbol_vector.svg", concept["svg_markup"])

        spec_doc = {
            "brand_name": brand_name,
            "tagline": tagline,
            "business_type": project["business_type"],
            "target_audience": project["target_audience"],
            "visual_style": project["visual_style"],
            "concept_title": concept["title"],
            "direction_type": concept["direction_type"],
            "version": concept["version"],
            "colors": {
                "primary": concept["primary_color"],
                "secondary": concept["secondary_color"],
                "accent": concept["accent_color"],
            },
            "image_prompt": concept["image_prompt"],
            "model_info": concept["model_info"],
        }
        zf.writestr("brand_guidelines.json", json.dumps(spec_doc, indent=2))

    return buf.getvalue()
