"""Stage B: Image Model — Cloud Diffusion (HF/Gemini/DALL-E) & Dual Local Synthesizers (Vector Architect + Generative Mesh)."""

from __future__ import annotations

import base64
import hashlib
import io
import math
from typing import Any

import httpx
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from .config import settings
from .image_processor import extract_transparent_symbol, find_system_font


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (r, g, b, alpha)


def _blend(c1: tuple[int, int, int, int], c2: tuple[int, int, int, int], t: float) -> tuple[int, int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
        int(c1[3] + (c2[3] - c1[3]) * t),
    )


def _is_light(rgba: tuple[int, int, int, int]) -> bool:
    return (0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]) > 158


def _regular_polygon(cx: float, cy: float, radius: float, sides: int, angle_deg: float = -90.0) -> list[tuple[float, float]]:
    return [
        (
            cx + radius * math.cos(math.radians(angle_deg + (360.0 / sides) * i)),
            cy + radius * math.sin(math.radians(angle_deg + (360.0 / sides) * i)),
        )
        for i in range(sides)
    ]


def _star_polygon(cx: float, cy: float, outer_r: float, inner_r: float, points: int, angle_deg: float = -90.0) -> list[tuple[float, float]]:
    pts = []
    for i in range(points * 2):
        r = outer_r if i % 2 == 0 else inner_r
        rad = math.radians(angle_deg + (180.0 / points) * i)
        pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
    return pts


def _draw_symbol_geometry(
    draw: ImageDraw.ImageDraw,
    archetype: str,
    cx: float,
    cy: float,
    scale: float,
    c1: tuple[int, int, int, int],
    c2: tuple[int, int, int, int],
    c3: tuple[int, int, int, int],
    brand_name: str,
    typo_style: str,
    seed_val: int,
    svg_shapes: list[str],
    c1_hex: str,
    c2_hex: str,
    c3_hex: str,
) -> None:
    """Draw 28 distinct high-precision symbols scaled around (cx, cy)."""
    s = scale
    rot = ((seed_val % 5) - 2) * 8

    def sx(v: float) -> float:
        return cx + v * s

    def sy(v: float) -> float:
        return cy + v * s

    def p_list(coords: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(sx(x), sy(y)) for x, y in coords]

    if archetype == "monogram":
        initials = "".join([w[0].upper() for w in brand_name.split() if w][:2]) or "B"
        draw.rounded_rectangle([sx(-560), sy(-560), sx(560), sy(560)], radius=int(210 * s), fill=c1)
        draw.rounded_rectangle([sx(-480), sy(-480), sx(480), sy(480)], radius=int(165 * s), fill=c2, outline=c3, width=max(4, int(20 * s)))
        font_path = find_system_font(typo_style)
        fsize = max(40, int((520 if len(initials) == 1 else 400) * s))
        font = ImageFont.truetype(font_path, fsize) if font_path else ImageFont.load_default()
        txt_col = (20, 20, 24, 255) if _is_light(c2) else (255, 255, 255, 255)
        draw.text((cx, cy), initials, fill=txt_col, font=font, anchor="mm")
        svg_shapes.append(
            f'<rect x="232" y="232" width="560" height="560" rx="105" fill="url(#g1)"/>'
            f'<text x="512" y="542" text-anchor="middle" dominant-baseline="middle" font-family="sans-serif" font-weight="800" font-size="{fsize//2}" fill="#FFFFFF">{initials}</text>'
        )

    elif archetype == "spark":
        pts = _star_polygon(cx, cy, 680 * s, 195 * s, 4, -90 + rot)
        pts2 = _star_polygon(cx, cy, 430 * s, 120 * s, 4, -45 + rot)
        draw.polygon(pts, fill=c1)
        draw.polygon(pts2, fill=_hex_to_rgba(c3_hex, 230))
        draw.ellipse([sx(-95), sy(-95), sx(95), sy(95)], fill=c2)
        draw.ellipse([sx(-42), sy(-42), sx(42), sy(42)], fill=(255, 255, 255, 245))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in pts)}" fill="url(#g1)"/>')

    elif archetype == "prism":
        outer = _regular_polygon(cx, cy, 660 * s, 3, -90)
        center_pt = (cx, cy + 75 * s)
        draw.polygon([outer[0], outer[2], center_pt], fill=c1)
        draw.polygon([outer[0], outer[1], center_pt], fill=c3)
        draw.polygon([outer[1], outer[2], center_pt], fill=c2)
        inner = _regular_polygon(cx, cy + 55 * s, 210 * s, 3, 90)
        draw.polygon(inner, fill=(255, 255, 255, 235))
        svg_shapes.append(
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in outer)}" fill="url(#g1)"/>'
        )

    elif archetype == "leaf":
        draw.polygon(p_list([(0, 560), (-440, 110), (-400, -340), (0, -600), (110, -110)]), fill=c1)
        draw.polygon(p_list([(0, 560), (460, 70), (420, -330), (40, -520), (-70, -60)]), fill=_hex_to_rgba(c3_hex, 225))
        draw.line(p_list([(0, 520), (0, -400)]), fill=(255, 255, 255, 235), width=max(4, int(36 * s)))
        draw.line(p_list([(0, 140), (-190, -40)]), fill=(255, 255, 255, 220), width=max(3, int(26 * s)))
        draw.line(p_list([(0, 20), (190, -160)]), fill=(255, 255, 255, 220), width=max(3, int(26 * s)))
        svg_shapes.append('<path d="M512 790 C270 650 270 320 512 200 C754 320 754 650 512 790 Z" fill="url(#g1)"/>')

    elif archetype == "shield":
        outer = p_list([(0, -640), (520, -460), (460, 120), (0, 660), (-460, 120), (-520, -460)])
        inner = p_list([(0, -510), (400, -365), (355, 75), (0, 515), (-355, 75), (-400, -365)])
        draw.polygon(outer, fill=c1)
        draw.polygon(inner, fill=c2)
        draw.line(p_list([(-190, 15), (-30, 185), (225, -145)]), fill=c3, width=max(6, int(74 * s)), joint="curve")
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in outer)}" fill="url(#g1)"/>')

    elif archetype == "rocket":
        # Sleek angled rocket body + fins + exhaust flame
        body = p_list([(0, -660), (220, -240), (200, 320), (-200, 320), (-220, -240)])
        left_fin = p_list([(-205, 100), (-440, 420), (-170, 320)])
        right_fin = p_list([(205, 100), (440, 420), (170, 320)])
        exhaust = p_list([(-110, 340), (0, 670), (110, 340)])
        draw.polygon(left_fin, fill=c2)
        draw.polygon(right_fin, fill=c2)
        draw.polygon(exhaust, fill=c3)
        draw.polygon(body, fill=c1)
        draw.ellipse([sx(-95), sy(-240), sx(95), sy(-50)], fill=(255, 255, 255, 240), outline=c3, width=max(3, int(24 * s)))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in body)}" fill="url(#g1)"/>')

    elif archetype == "bolt":
        bolt = p_list([(120, -660), (-360, 40), (-30, 40), (-150, 660), (380, -70), (40, -70)])
        draw.polygon(bolt, fill=c1)
        bolt_in = p_list([(75, -500), (-230, 5), (25, 5), (-70, 460), (245, -35), (-5, -35)])
        draw.polygon(bolt_in, fill=c3)
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in bolt)}" fill="url(#g1)"/>')

    elif archetype == "globe":
        r = 580 * s
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c2, outline=c1, width=max(5, int(44 * s)))
        draw.ellipse([cx - r * 0.48, cy - r, cx + r * 0.48, cy + r], outline=c3, width=max(4, int(30 * s)))
        draw.line([(cx - r, cy), (cx + r, cy)], fill=c1, width=max(4, int(30 * s)))
        draw.arc([cx - r * 0.88, cy - r * 0.65, cx + r * 0.88, cy - r * 0.05], 15, 165, fill=c3, width=max(3, int(24 * s)))
        draw.arc([cx - r * 0.88, cy + r * 0.05, cx + r * 0.88, cy + r * 0.65], 195, 345, fill=c3, width=max(3, int(24 * s)))
        svg_shapes.append(f'<circle cx="512" cy="512" r="{r/2:.1f}" fill="none" stroke="url(#g1)" stroke-width="22"/>')

    elif archetype == "cube":
        top = p_list([(0, -620), (540, -310), (0, 0), (-540, -310)])
        left = p_list([(-540, -310), (0, 0), (0, 620), (-540, 310)])
        right = p_list([(540, -310), (0, 0), (0, 620), (540, 310)])
        draw.polygon(top, fill=c3)
        draw.polygon(left, fill=c1)
        draw.polygon(right, fill=c2)
        draw.line(p_list([(0, 0), (0, 620)]), fill=(255, 255, 255, 220), width=max(3, int(20 * s)))
        draw.line(p_list([(-540, -310), (0, 0), (540, -310)]), fill=(255, 255, 255, 220), width=max(3, int(20 * s)))
        svg_shapes.append(
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in top)}" fill="{c3_hex}"/>'
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in left)}" fill="{c1_hex}"/>'
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in right)}" fill="{c2_hex}"/>'
        )

    elif archetype == "diamond":
        crown = p_list([(-340, -480), (340, -480), (600, -140), (-600, -140)])
        pavilion = p_list([(-600, -140), (600, -140), (0, 580)])
        center_facet = p_list([(-220, -140), (220, -140), (0, 580)])
        top_facet = p_list([(-220, -140), (0, -480), (220, -140)])
        draw.polygon(crown, fill=c3)
        draw.polygon(pavilion, fill=c1)
        draw.polygon(center_facet, fill=c2)
        draw.polygon(top_facet, fill=(255, 255, 255, 165))
        svg_shapes.append(
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in crown)}" fill="{c3_hex}"/>'
            f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in pavilion)}" fill="{c1_hex}"/>'
        )

    elif archetype == "heart":
        r = 285 * s
        draw.ellipse([cx - r * 1.95, cy - r * 1.4, cx + r * 0.05, cy + r * 0.6], fill=c1)
        draw.ellipse([cx - r * 0.05, cy - r * 1.4, cx + r * 1.95, cy + r * 0.6], fill=c3)
        draw.polygon([(cx - r * 1.85, cy - r * 0.1), (cx + r * 1.85, cy - r * 0.1), (cx, cy + 560 * s)], fill=c1)
        draw.ellipse([cx - 105 * s, cy - 110 * s, cx + 105 * s, cy + 100 * s], fill=(255, 255, 255, 225))
        svg_shapes.append('<path d="M512 780 C240 600 220 340 370 280 C450 250 512 330 512 330 C512 330 574 250 654 280 C804 340 784 600 512 780 Z" fill="url(#g1)"/>')

    elif archetype == "sun":
        rays = _star_polygon(cx, cy, 660 * s, 430 * s, 12, -90 + rot)
        draw.polygon(rays, fill=c3)
        draw.ellipse([sx(-360), sy(-360), sx(360), sy(360)], fill=c1)
        draw.ellipse([sx(-220), sy(-220), sx(220), sy(220)], fill=(255, 255, 255, 95))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in rays)}" fill="{c3_hex}"/><circle cx="512" cy="512" r="180" fill="{c1_hex}"/>')

    elif archetype == "moon":
        draw.ellipse([sx(-560), sy(-560), sx(560), sy(560)], fill=c1)
        draw.ellipse([sx(-220), sy(-620), sx(660), sy(260)], fill=(0, 0, 0, 0))
        # Crescent using polygon arc approximation
        crescent_mask = Image.new("L", (draw.im.size[0], draw.im.size[1]), 0)
        cm = ImageDraw.Draw(crescent_mask)
        cm.ellipse([sx(-540), sy(-540), sx(540), sy(540)], fill=255)
        cm.ellipse([sx(-200), sy(-580), sx(640), sy(260)], fill=0)
        # Draw crescent onto canvas via colored overlay
        star_pts = _star_polygon(sx(250), sy(-240), 170 * s, 55 * s, 4, 0)
        draw.pieslice([sx(-520), sy(-520), sx(520), sy(520)], 40, 310, fill=c1)
        draw.ellipse([sx(-220), sy(-340), sx(380), sy(260)], fill=c2)
        draw.polygon(star_pts, fill=c3)
        svg_shapes.append('<circle cx="480" cy="512" r="240" fill="url(#g1)"/>')

    elif archetype == "book":
        left_p = p_list([(-560, -340), (-30, -240), (-30, 440), (-560, 340)])
        right_p = p_list([(560, -340), (30, -240), (30, 440), (560, 340)])
        draw.polygon(left_p, fill=c1)
        draw.polygon(right_p, fill=c3)
        draw.line(p_list([(0, -240), (0, 470)]), fill=c2, width=max(5, int(36 * s)))
        for ly in (-120, 20, 160):
            draw.line(p_list([(-430, ly - 30), (-140, ly + 25)]), fill=(255, 255, 255, 220), width=max(3, int(22 * s)))
            draw.line(p_list([(140, ly + 25), (430, ly - 30)]), fill=(255, 255, 255, 220), width=max(3, int(22 * s)))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in left_p)}" fill="{c1_hex}"/><polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in right_p)}" fill="{c3_hex}"/>')

    elif archetype == "music":
        draw.ellipse([sx(-420), sy(180), sx(-80), sy(500)], fill=c1)
        draw.ellipse([sx(120), sy(80), sx(460), sy(400)], fill=c3)
        draw.line(p_list([(-120, 320), (-120, -400), (420, -520), (420, 220)]), fill=c1, width=max(6, int(72 * s)), joint="curve")
        draw.line(p_list([(-120, -240), (420, -360)]), fill=c3, width=max(5, int(52 * s)))
        svg_shapes.append(f'<circle cx="387" cy="682" r="85" fill="{c1_hex}"/><circle cx="657" cy="632" r="85" fill="{c3_hex}"/>')

    elif archetype == "camera":
        draw.rounded_rectangle([sx(-580), sy(-360), sx(580), sy(420)], radius=int(120 * s), fill=c1)
        draw.polygon(p_list([(-230, -360), (-140, -520), (140, -520), (230, -360)]), fill=c2)
        draw.ellipse([sx(-270), sy(-240), sx(270), sy(300)], fill=c2, outline=(255, 255, 255, 235), width=max(4, int(34 * s)))
        draw.ellipse([sx(-135), sy(-105), sx(135), sy(165)], fill=c3)
        draw.ellipse([sx(310), sy(-240), sx(410), sy(-140)], fill=c3)
        svg_shapes.append(f'<rect x="222" y="332" width="580" height="390" rx="60" fill="url(#g1)"/><circle cx="512" cy="527" r="135" fill="{c2_hex}"/>')

    elif archetype == "house":
        roof = p_list([(-600, 40), (0, -540), (600, 40)])
        base = p_list([(-420, 20), (420, 20), (420, 520), (-420, 520)])
        door = [sx(-110), sy(190), sx(110), sy(520)]
        draw.polygon(base, fill=c2)
        draw.polygon(roof, fill=c1)
        draw.rounded_rectangle(door, radius=int(45 * s), fill=c3)
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in roof)}" fill="{c1_hex}"/><rect x="302" y="522" width="420" height="250" fill="{c2_hex}"/>')

    elif archetype == "medical":
        draw.rounded_rectangle([sx(-180), sy(-560), sx(180), sy(560)], radius=int(65 * s), fill=c1)
        draw.rounded_rectangle([sx(-560), sy(-180), sx(560), sy(180)], radius=int(65 * s), fill=c3)
        draw.ellipse([sx(-105), sy(-105), sx(105), sy(105)], fill=(255, 255, 255, 230))
        svg_shapes.append(f'<rect x="422" y="232" width="180" height="560" rx="32" fill="{c1_hex}"/><rect x="232" y="422" width="560" height="180" rx="32" fill="{c3_hex}"/>')

    elif archetype == "wings":
        for side in (-1, 1):
            col = c1 if side == -1 else c3
            for tier, (y0, x_out, y_tip) in enumerate([(-420, 620, -280), (-140, 520, -20), (140, 380, 220)]):
                wing = p_list([(side * 40, y0 + 180), (side * x_out, y_tip), (side * (x_out - 90), y_tip + 170), (side * 40, y0 + 300)])
                draw.polygon(wing, fill=col if tier != 1 else c2)
        draw.ellipse([sx(-75), sy(-140), sx(75), sy(320)], fill=c2)
        svg_shapes.append('<path d="M512 400 L780 280 L710 460 L512 520 L314 460 L244 280 Z" fill="url(#g1)"/>')

    elif archetype == "crown":
        crown_pts = p_list([(-520, 320), (-580, -260), (-260, 40), (0, -460), (260, 40), (580, -260), (520, 320)])
        draw.polygon(crown_pts, fill=c1)
        draw.rounded_rectangle([sx(-530), sy(360), sx(530), sy(485)], radius=int(55 * s), fill=c3)
        for px, py in [(-580, -300), (0, -505), (580, -300)]:
            draw.ellipse([sx(px - 62), sy(py - 62), sx(px + 62), sy(py + 62)], fill=c3)
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in crown_pts)}" fill="url(#g1)"/>')

    elif archetype == "compass":
        draw.ellipse([sx(-580), sy(-580), sx(580), sy(580)], outline=c1, width=max(6, int(68 * s)))
        draw.polygon(p_list([(0, -500), (135, 0), (-135, 0)]), fill=c3)
        draw.polygon(p_list([(0, 500), (135, 0), (-135, 0)]), fill=c2)
        draw.ellipse([sx(-85), sy(-85), sx(85), sy(85)], fill=(255, 255, 255, 255), outline=c1, width=max(4, int(24 * s)))
        svg_shapes.append('<circle cx="512" cy="512" r="290" fill="none" stroke="url(#g1)" stroke-width="34"/>')

    elif archetype == "flame":
        outer = p_list([(0, -640), (410, -120), (430, 290), (195, 580), (-195, 580), (-430, 290), (-380, -60), (-110, -290)])
        inner = p_list([(15, -240), (240, 110), (160, 480), (-160, 480), (-220, 145)])
        draw.polygon(outer, fill=c1)
        draw.polygon(inner, fill=c3)
        draw.ellipse([sx(-95), sy(195), sx(95), sy(390)], fill=(255, 255, 255, 235))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in outer)}" fill="url(#g1)"/>')

    elif archetype == "infinity":
        draw.ellipse([sx(-600), sy(-300), sx(35), sy(300)], outline=c1, width=max(8, int(96 * s)))
        draw.ellipse([sx(-35), sy(-300), sx(600), sy(300)], outline=c3, width=max(8, int(96 * s)))
        draw.ellipse([sx(-95), sy(-95), sx(95), sy(95)], fill=c2)
        svg_shapes.append(f'<circle cx="370" cy="512" r="150" fill="none" stroke="{c1_hex}" stroke-width="48"/><circle cx="654" cy="512" r="150" fill="none" stroke="{c3_hex}" stroke-width="48"/>')

    elif archetype == "circuit":
        hex_pts = _regular_polygon(cx, cy, 580 * s, 6, -90)
        draw.polygon(hex_pts, fill=c2, outline=c1, width=max(5, int(48 * s)))
        nodes = [(0, 0), (-260, -190), (260, -190), (-240, 210), (240, 210)]
        for nx, ny in nodes[1:]:
            draw.line([(cx, cy), (sx(nx), sy(ny))], fill=c3, width=max(4, int(38 * s)))
        for i, (nx, ny) in enumerate(nodes):
            r = (110 if i == 0 else 76) * s
            draw.ellipse([sx(nx) - r, sy(ny) - r, sx(nx) + r, sy(ny) + r], fill=c1 if i == 0 else c3, outline=(255, 255, 255, 240), width=max(3, int(18 * s)))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in hex_pts)}" fill="{c2_hex}" stroke="{c1_hex}" stroke-width="24"/>')

    elif archetype == "lotus":
        petals = [
            [(0, 390), (-490, 230), (-510, -140), (-160, 55)],
            [(0, 390), (490, 230), (510, -140), (160, 55)],
            [(0, 390), (-300, -35), (-230, -420), (0, -125)],
            [(0, 390), (300, -35), (230, -420), (0, -125)],
        ]
        for i, p in enumerate(petals):
            draw.polygon(p_list(p), fill=c1 if i < 2 else c3)
        center_petal = p_list([(0, 410), (-170, -105), (0, -570), (170, -105)])
        draw.polygon(center_petal, fill=_blend(c1, c3, 0.5), outline=(255, 255, 255, 225), width=max(3, int(16 * s)))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in center_petal)}" fill="url(#g1)"/>')

    elif archetype == "mountain":
        draw.ellipse([sx(-600), sy(-600), sx(600), sy(600)], outline=c1, width=max(5, int(42 * s)))
        draw.ellipse([sx(150), sy(-360), sx(340), sy(-170)], fill=c3)
        m1 = p_list([(-490, 370), (-120, -340), (250, 370)])
        m2 = p_list([(-55, 370), (220, -175), (490, 370)])
        draw.polygon(m1, fill=c1)
        draw.polygon(m2, fill=c2)
        draw.polygon(p_list([(-120, -340), (-220, -145), (-120, -190), (-20, -145)]), fill=(255, 255, 255, 240))
        svg_shapes.append(f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in m1)}" fill="{c1_hex}"/>')

    elif archetype == "wave":
        draw.ellipse([sx(-600), sy(-600), sx(600), sy(600)], fill=c2)
        for i, col in enumerate([c1, c3, (255, 255, 255, 235)]):
            y_off = (-155 + i * 165) * s
            pts = []
            for step in range(25):
                t = step / 24.0
                x = cx - 480 * s + t * 960 * s
                y = cy + y_off + math.sin(t * math.pi * 2.2 + i * 0.7) * 120 * s
                pts.append((x, y))
            draw.line(pts, fill=col, width=max(6, int(82 * s)), joint="curve")
        svg_shapes.append(f'<circle cx="512" cy="512" r="300" fill="{c2_hex}"/>')

    else:  # "cup"
        draw.rounded_rectangle([sx(-360), sy(-120), sx(280), sy(470)], radius=int(135 * s), fill=c1)
        draw.arc([sx(160), sy(-35), sx(490), sy(295)], -90, 90, fill=c1, width=max(6, int(62 * s)))
        draw.rounded_rectangle([sx(-450), sy(500), sx(365), sy(580)], radius=int(38 * s), fill=c2)
        for sx_off in (-185, -35, 115):
            draw.arc([sx(sx_off - 60), sy(-450), sx(sx_off + 60), sy(-190)], 90, 270, fill=c3, width=max(4, int(38 * s)))
        svg_shapes.append(f'<rect x="332" y="452" width="320" height="295" rx="68" fill="url(#g1)"/>')


def _draw_frame_shape(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    frame_shape: str,
    fill: tuple[int, int, int, int] | None,
    outline: tuple[int, int, int, int] | None,
    width: int,
) -> None:
    if frame_shape == "squircle":
        draw.rounded_rectangle(
            [cx - 800, cy - 800, cx + 800, cy + 800],
            radius=300,
            fill=fill,
            outline=outline,
            width=width,
        )
    elif frame_shape == "hexagon":
        pts = _regular_polygon(cx, cy, 830, 6, -90)
        draw.polygon(pts, fill=fill, outline=outline, width=width)
    elif frame_shape == "diamond":
        pts = _regular_polygon(cx, cy, 840, 4, -90)
        draw.polygon(pts, fill=fill, outline=outline, width=width)
    elif frame_shape == "shield":
        pts = [
            (cx, cy - 820),
            (cx + 710, cy - 580),
            (cx + 620, cy + 160),
            (cx, cy + 840),
            (cx - 620, cy + 160),
            (cx - 710, cy - 580),
        ]
        draw.polygon(pts, fill=fill, outline=outline, width=width)
    elif frame_shape == "circle":
        draw.ellipse(
            [cx - 815, cy - 815, cx + 815, cy + 815],
            fill=fill,
            outline=outline,
            width=width,
        )


def _draw_local_vector_logo(
    spec: dict[str, Any], brand_name: str, seed_text: str, out_size: int = 1024
) -> tuple[Image.Image, str]:
    """Render a crisp 4x supersampled compositional vector logo honoring all user adjustments."""
    hi = 2048
    cx, cy = hi / 2.0, hi / 2.0
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    c1_hex = spec["primary_color"]
    c2_hex = spec["secondary_color"]
    c3_hex = spec["accent_color"]
    c1 = _hex_to_rgba(c1_hex, 255)
    c2 = _hex_to_rgba(c2_hex, 255)
    c3 = _hex_to_rgba(c3_hex, 255)

    seed_val = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    render_mode = spec.get("render_mode", "duotone")
    frame_shape = spec.get("frame_shape", "none")
    if frame_shape == "none" and spec.get("has_frame"):
        frame_shape = "squircle"
    has_orbit = bool(spec.get("has_orbit", False))
    has_rays = bool(spec.get("has_rays", False))
    has_sparkles = bool(spec.get("has_sparkles", False))
    rotation_deg = int(spec.get("rotation_deg", 0))
    stroke_scale = float(spec.get("stroke_scale", 1.0))
    icon_scale = float(spec.get("icon_scale", 1.0))
    layout = spec.get("layout_variant", "focal")
    archetype = spec.get("archetype", "spark")

    svg_shapes: list[str] = [
        f'<defs><linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{c1_hex}"/><stop offset="100%" stop-color="{c3_hex}"/></linearGradient></defs>'
    ]

    # 1. Decorative rays / sparkles / orbit layers
    if has_rays:
        for i in range(16):
            ang = math.radians(i * 22.5)
            p1 = (cx + 760 * math.cos(ang), cy + 760 * math.sin(ang))
            p2 = (cx + 895 * math.cos(ang), cy + 895 * math.sin(ang))
            draw.line([p1, p2], fill=c3, width=max(8, int(18 * stroke_scale)))

    if has_orbit:
        w_orb = max(10, int(28 * stroke_scale))
        draw.arc([cx - 880, cy - 880, cx + 880, cy + 880], 22, 158, fill=c3, width=w_orb)
        draw.arc([cx - 880, cy - 880, cx + 880, cy + 880], 202, 338, fill=c1, width=w_orb)
        for ang in (22, 202):
            rad = math.radians(ang)
            dx, dy = cx + 880 * math.cos(rad), cy + 880 * math.sin(rad)
            draw.ellipse([dx - 38, dy - 38, dx + 38, dy + 38], fill=c3)
        svg_shapes.append(f'<circle cx="512" cy="512" r="440" fill="none" stroke="{c3_hex}" stroke-width="12" stroke-dasharray="180 90"/>')

    if has_sparkles:
        for sx_p, sy_p, sr in [(-720, -640, 68), (740, -560, 52), (660, 680, 60)]:
            draw.polygon(_star_polygon(cx + sx_p, cy + sy_p, sr, sr * 0.3, 4, 0), fill=c3)

    # 2. Negative-Space Cutout mode: solid badge frame with symbol punched out of alpha
    if render_mode == "cutout":
        badge_shape = frame_shape if frame_shape != "none" else "squircle"
        badge_img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge_img, "RGBA")
        _draw_frame_shape(bd, cx, cy, badge_shape, fill=c1, outline=c3, width=max(8, int(28 * stroke_scale)))

        sym_mask_rgba = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sym_mask_rgba, "RGBA")
        _draw_symbol_geometry(
            sd, archetype, cx, cy, 0.72 * icon_scale,
            (255, 255, 255, 255), (255, 255, 255, 255), (255, 255, 255, 255),
            brand_name, spec.get("typography_style", "sans"), seed_val,
            svg_shapes, c1_hex, c2_hex, c3_hex,
        )
        if rotation_deg != 0:
            sym_mask_rgba = sym_mask_rgba.rotate(rotation_deg, resample=Image.Resampling.BICUBIC, center=(cx, cy))

        badge_alpha = badge_img.getchannel("A")
        cut_alpha = sym_mask_rgba.getchannel("A")
        final_alpha = ImageChops.subtract(badge_alpha, cut_alpha)
        badge_img.putalpha(final_alpha)
        img.alpha_composite(badge_img)
    else:
        # Standard Duotone / Outline / Frame composition
        sym_scale = 0.94 * icon_scale
        if frame_shape != "none":
            stroke_w = max(10, int(42 * stroke_scale))
            fill_col = _hex_to_rgba(c1_hex, 22) if render_mode != "outline" else None
            _draw_frame_shape(draw, cx, cy, frame_shape, fill=fill_col, outline=c1, width=stroke_w)
            sym_scale = 0.72 * icon_scale

        sym_layer = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sym_layer, "RGBA")

        if layout == "monogram_fusion" and archetype != "monogram":
            _draw_symbol_geometry(
                sd, archetype, cx - 75, cy - 55, sym_scale * 0.84,
                c1, c2, c3, brand_name, spec.get("typography_style", "sans"),
                seed_val, svg_shapes, c1_hex, c2_hex, c3_hex,
            )
            initial = (brand_name.strip()[:1] or "B").upper()
            bx, by, br = cx + 410, cy + 410, 210
            sd.ellipse([bx - br, by - br, bx + br, by + br], fill=c2, outline=(255, 255, 255, 240), width=26)
            font_path = find_system_font(spec.get("typography_style", "display"))
            font = ImageFont.truetype(font_path, 220) if font_path else ImageFont.load_default()
            tcol = (20, 20, 24, 255) if _is_light(c2) else (255, 255, 255, 255)
            sd.text((bx, by), initial, fill=tcol, font=font, anchor="mm")
        else:
            _draw_symbol_geometry(
                sd, archetype, cx, cy, sym_scale,
                c1, c2, c3, brand_name, spec.get("typography_style", "sans"),
                seed_val, svg_shapes, c1_hex, c2_hex, c3_hex,
            )

        if render_mode == "outline":
            # Convert filled symbol silhouette into crisp hollow line-art contours
            alpha = sym_layer.getchannel("A")
            eroded = alpha.filter(ImageFilter.MinFilter(max(9, int(25 * stroke_scale)) | 1))
            edge_alpha = ImageChops.subtract(alpha, eroded)
            outline_layer = Image.new("RGBA", (hi, hi), c1)
            outline_layer.putalpha(edge_alpha)
            sym_layer = outline_layer

        if rotation_deg != 0:
            sym_layer = sym_layer.rotate(rotation_deg, resample=Image.Resampling.BICUBIC, center=(cx, cy))

        img.alpha_composite(sym_layer)

    final_img = img.resize((out_size, out_size), Image.Resampling.LANCZOS)
    svg_markup = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        + "".join(svg_shapes)
        + "</svg>"
    )
    return final_img, svg_markup


def _draw_local_generative_mesh(
    spec: dict[str, Any], brand_name: str, seed_text: str, out_size: int = 1024
) -> tuple[Image.Image, str]:
    """Second distinct local model: luminous layered glassmorphic mesh + aura synthesis."""
    hi = 1024
    cx, cy = hi / 2.0, hi / 2.0
    c1_hex = spec["primary_color"]
    c2_hex = spec["secondary_color"]
    c3_hex = spec["accent_color"]
    c1 = _hex_to_rgba(c1_hex, 255)
    c2 = _hex_to_rgba(c2_hex, 255)
    c3 = _hex_to_rgba(c3_hex, 255)

    # 1. Soft blurred gradient aura base inside a crisp squircle tile
    aura = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura, "RGBA")
    ad.ellipse([140, 140, 740, 740], fill=_hex_to_rgba(c1_hex, 210))
    ad.ellipse([300, 260, 880, 860], fill=_hex_to_rgba(c3_hex, 195))
    ad.ellipse([240, 420, 780, 900], fill=_hex_to_rgba(c2_hex, 150))
    aura = aura.filter(ImageFilter.GaussianBlur(radius=68))

    # Clip aura inside a smooth squircle mask
    mask = Image.new("L", (hi, hi), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([120, 120, hi - 120, hi - 120], radius=240, fill=255)

    canvas = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    bg_tile = Image.new("RGBA", (hi, hi), _hex_to_rgba(c2_hex, 235))
    bg_tile.alpha_composite(aura)
    canvas.paste(bg_tile, (0, 0), mask)

    # 2. Translucent glassmorphic sheen & orbital light arc
    overlay = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay, "RGBA")
    od.rounded_rectangle([126, 126, hi - 126, hi - 126], radius=234, outline=(255, 255, 255, 110), width=6)
    od.pieslice([140, 60, hi - 140, 560], 180, 360, fill=(255, 255, 255, 36))
    canvas.alpha_composite(overlay)

    # 3. Foreground high-contrast crisp white/gold symbol
    sym_layer = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sym_layer, "RGBA")
    seed_val = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    svg_shapes: list[str] = []
    _draw_symbol_geometry(
        sd,
        spec.get("archetype", "spark"),
        1024,
        1024,
        0.64,
        (255, 255, 255, 245),
        _hex_to_rgba(c3_hex, 245),
        (255, 255, 255, 195),
        brand_name,
        spec.get("typography_style", "sans"),
        seed_val,
        svg_shapes,
        "#FFFFFF",
        c3_hex,
        "#FFFFFF",
    )
    sym_resized = sym_layer.resize((hi, hi), Image.Resampling.LANCZOS)
    canvas.alpha_composite(sym_resized)

    if out_size != hi:
        canvas = canvas.resize((out_size, out_size), Image.Resampling.LANCZOS)

    svg_markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'<defs><linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{c1_hex}"/><stop offset="100%" stop-color="{c3_hex}"/></linearGradient></defs>'
        f'<rect x="120" y="120" width="784" height="784" rx="220" fill="url(#g1)"/>'
        + "".join(svg_shapes)
        + "</svg>"
    )
    return canvas, svg_markup


def _draw_local_abstract_poly(
    spec: dict[str, Any], brand_name: str, seed_text: str, out_size: int = 1024
) -> tuple[Image.Image, str]:
    """Third distinct local model: kinetic radial shards & layered isometric poly emblem."""
    hi = 2048
    cx, cy = hi / 2.0, hi / 2.0
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    c1_hex = spec["primary_color"]
    c2_hex = spec["secondary_color"]
    c3_hex = spec["accent_color"]
    c1 = _hex_to_rgba(c1_hex, 240)
    c2 = _hex_to_rgba(c2_hex, 245)
    c3 = _hex_to_rgba(c3_hex, 220)

    seed_val = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:8], 16)
    base_angle = (seed_val % 6) * 15.0

    # Kinetic radial shards rotated around center
    num_shards = 6 + (seed_val % 3) * 2
    for i in range(num_shards):
        ang = base_angle + (360.0 / num_shards) * i
        rad1 = math.radians(ang)
        rad2 = math.radians(ang + (210.0 / num_shards))
        r_in = 340
        r_out = 860 if i % 2 == 0 else 730
        p1 = (cx + r_in * math.cos(rad1), cy + r_in * math.sin(rad1))
        p2 = (cx + r_out * math.cos(rad1 + 0.14), cy + r_out * math.sin(rad1 + 0.14))
        p3 = (cx + r_out * 0.84 * math.cos(rad2), cy + r_out * 0.84 * math.sin(rad2))
        p4 = (cx + r_in * math.cos(rad2), cy + r_in * math.sin(rad2))
        col = c1 if i % 2 == 0 else _hex_to_rgba(c3_hex, 195)
        draw.polygon([p1, p2, p3, p4], fill=col)

    # Central crisp polygon medallion holding the requested archetype
    med_pts = _regular_polygon(cx, cy, 520, 8, -22.5)
    draw.polygon(med_pts, fill=c2, outline=(255, 255, 255, 245), width=28)

    svg_shapes: list[str] = []
    _draw_symbol_geometry(
        draw,
        spec.get("archetype", "spark"),
        cx,
        cy,
        0.52,
        (255, 255, 255, 245) if not _is_light(c2) else c1,
        c3,
        c1 if not _is_light(c2) else c3,
        brand_name,
        spec.get("typography_style", "display"),
        seed_val,
        svg_shapes,
        c1_hex,
        c2_hex,
        c3_hex,
    )

    final_img = img.resize((out_size, out_size), Image.Resampling.LANCZOS)
    svg_markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'<circle cx="512" cy="512" r="410" fill="{c1_hex}" opacity="0.25"/>'
        f'<polygon points="{" ".join(f"{x/2:.1f},{y/2:.1f}" for x, y in med_pts)}" fill="{c2_hex}"/>'
        + "".join(svg_shapes)
        + "</svg>"
    )
    return final_img, svg_markup


def _generate_huggingface_image(prompt: str, negative_prompt: str) -> Image.Image:
    url = f"https://router.huggingface.co/hf-inference/models/{settings.hf_image_model}"
    headers = {"Authorization": f"Bearer {settings.hf_token}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "negative_prompt": negative_prompt,
            "width": 768,
            "height": 768,
        },
    }
    with httpx.Client(timeout=90.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        raw = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        return extract_transparent_symbol(raw)


def _generate_openai_image(prompt: str) -> Image.Image:
    url = "https://api.openai.com/v1/images/generations"
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_image_model,
        "prompt": prompt,
        "n": 1,
        "size": "1024x1024",
        "response_format": "b64_json",
    }
    with httpx.Client(timeout=90.0) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        b64 = resp.json()["data"][0]["b64_json"]
        raw = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
        return extract_transparent_symbol(raw)


def _generate_gemini_image(prompt: str) -> Image.Image:
    model = settings.gemini_image_model.strip()
    if "imagen" in model.lower():
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:predict?key={settings.gemini_api_key}"
        )
        payload = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": "1:1"},
        }
        with httpx.Client(timeout=90.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            b64 = resp.json()["predictions"][0]["bytesBase64Encoded"]
            raw = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
            return extract_transparent_symbol(raw)

    # Gemini multimodal image generation (e.g. gemini-2.0-flash-exp-image-generation)
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={settings.gemini_api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
    }
    with httpx.Client(timeout=90.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        parts = resp.json()["candidates"][0]["content"]["parts"]
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                raw = Image.open(io.BytesIO(base64.b64decode(inline["data"]))).convert("RGBA")
                return extract_transparent_symbol(raw)
        raise ValueError("Gemini response did not contain image bytes")


def generate_logo_symbol(
    spec: dict[str, Any], brand_name: str, seed_text: str, provider: str
) -> tuple[Image.Image, str | None, dict]:
    """Generate a transparent RGBA logo symbol using the selected Image Model."""
    if provider == "local_generative":
        img, svg = _draw_local_generative_mesh(spec, brand_name, seed_text)
        return img, svg, {
            "image_provider": "local_generative",
            "image_model": "Procedural Layered Glass & Aura Synthesizer",
        }

    if provider == "local_abstract":
        img, svg = _draw_local_abstract_poly(spec, brand_name, seed_text)
        return img, svg, {
            "image_provider": "local_abstract",
            "image_model": "Kinetic Radial & Isometric Poly Synthesizer",
        }

    if provider in {"huggingface", "openai", "gemini"}:
        try:
            if provider == "huggingface":
                img = _generate_huggingface_image(
                    spec["image_prompt"], spec["negative_prompt"]
                )
                return img, None, {
                    "image_provider": "huggingface",
                    "image_model": settings.hf_image_model,
                }
            if provider == "openai":
                img = _generate_openai_image(spec["image_prompt"])
                return img, None, {
                    "image_provider": "openai",
                    "image_model": settings.openai_image_model,
                }
            if provider == "gemini":
                img = _generate_gemini_image(spec["image_prompt"])
                return img, None, {
                    "image_provider": "gemini",
                    "image_model": settings.gemini_image_model,
                }
        except Exception as exc:
            img, svg = _draw_local_vector_logo(spec, brand_name, seed_text)
            return img, svg, {
                "image_provider": "local_vector",
                "image_model": "4x SSAA Compositional Vector + SVG (Fallback)",
                "image_fallback_reason": f"{provider} Image API error: {str(exc)[:180]}",
            }

    img, svg = _draw_local_vector_logo(spec, brand_name, seed_text)
    return img, svg, {
        "image_provider": "local_vector",
        "image_model": "4x SSAA Compositional Vector + SVG",
    }
