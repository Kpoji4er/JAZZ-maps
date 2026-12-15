#!/usr/bin/env python3
"""Render an annotated Grand Chien 3.0 tactical sector map from JAZZ Maps/items.lua.

Draws on top of ``Images/GrandChien2.png`` using exact JA3 engine sector projection:
  - Sector grid (A1..P32)
  - Passability overlays (Land, Land & Water, Water, Blocked with translucent hatch)
  - Stage 1 fixed sectors highlight & unreachable playable sectors highlight
  - Transition availability on every shared edge:
      * Symmetric & asymmetric BlockTravel (plus intentional 1-way landing beaches)
      * Symmetric & asymmetric BlockTravelRiver (plus redundant river+land overlaps)
      * Valid, asymmetric, and broken Roads
      * Open/locked Port sea exits
  - Sector IDs, localized display names (Cyrillic-safe), and POI/status badges
    (PORT, PORT LOCK, DEAD PORT, AIM, MINE, OP, HOSP, REP, UG, W+MAP, UNREACH, S1 FIX)
  - Bottom legend panel with live graph metrics

Outputs (default to ``JAZZ Maps/.tmp/``):
  - ``GrandChien_sectors_full_8192x4396.png`` (native 1:1 resolution + legend)
  - ``GrandChien_sectors_4096x2198.jpg`` (fast-preview half-size JPG)
  - ``GrandChien_ernie_crop_1to1.png`` (native 1:1 crop of Ernie Island H1..N8)
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None

# Reuse exact parser and graph reachability from validate_sector_graph.py
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_sector_graph as vsg  # noqa: E402
import audit_tactical_entrances as ate  # noqa: E402

COLS = vsg.COLS
ROWS = vsg.ROWS
LETTERS = vsg.LETTERS
DIRS = vsg.DIRS
OPP = vsg.OPP

# Sectors modified/fixed in Stage 1 (Ernie ports, coasts, ridge/road/arrival cleanup)
STAGE1_FIXED_SECTORS = {
    "H3", "H4", "H6", "H7",
    "I2", "I3", "I5", "I7", "I8",
    "K4", "K7",
    "L1", "L2", "L3", "L5", "L6", "L7",
    "M6", "N1", "N3", "N4", "N6",
}

# Key sectors structurally fixed in Stage 2 (Water->Blocked 15, A1/L11/L13, Seagull move, L18, unblocked gates, dead ports)
STAGE2_FIXED_SECTORS = {
    # 15 Water -> Blocked
    "M19", "M20", "M21", "M23", "N17", "N18", "N19", "N20",
    "F16", "C25", "D25", "A27", "H26", "K25", "O9",
    # Water+Map -> Land and Water (+ island ports L11/L13)
    "A1", "L11", "L13",
    # Seagull Island relocation & river channel L18
    "C3", "C4", "D4", "D5", "E3", "F4", "F5", "L18",
    # Unblock gates (19 sectors unlocked + B9/A14/B14/A20) + deduped placeholders & A11<->A12, A14<->A15 barriers
    "A11", "A12", "A14", "A15", "A20", "B9", "B14", "B20", "C20", "C21", "E19", "F19", "K26", "N28", "N29", "L31", "M31",
    # Dead inland ports removed
    "A26", "F13", "F28", "G22", "H19", "H32", "J25",
}

# Remaining Water-without-Map watchlist (empty if all 15 are fixed)
STAGE2_WATER_ON_LAND = {
    "M19", "M20", "M21", "M23", "N17", "N18", "N19", "N20",
    "F16", "C25", "D25", "A27", "H26", "K25", "O9",
}

# Exact JA3 engine math (XSatelliteViewMap:ValidateAndInitSizes & DrawContent)
SECTOR_W = 356
SECTOR_H = 356
MAP_W = max(9966, COLS * SECTOR_W)  # 11392
MAP_H = max(5704, ROWS * SECTOR_H)  # 5704


def mul_div_round(a: int, b: int, c: int) -> int:
    return (a * b + c // 2) // c


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def parse_extra_sector_meta(items_text: str) -> tuple[dict[str, dict], set[str]]:
    """Extract extra POI flags (Mine, Guardpost, Hospital, RepairShop, ShowCity) and underground ids."""
    extra: dict[str, dict] = {}
    underground_ground_ids: set[str] = set()

    def scan_blocks(chunk: str) -> None:
        starts = [m.start() for m in re.finditer(r"PlaceObj\('SatelliteSector',\s*\{", chunk)]
        for i, st in enumerate(starts):
            en = starts[i + 1] if i + 1 < len(starts) else len(chunk)
            blk = chunk[st:en]
            m_id = re.search(r"'Id',\s*\"([^\"]+)\"", blk)
            if not m_id:
                continue
            sid = m_id.group(1)
            if "_Underground" in sid:
                m_g = re.search(r"'GroundSector',\s*\"([^\"]+)\"", blk)
                underground_ground_ids.add(m_g.group(1) if m_g else sid.replace("_Underground", ""))
                continue
            if not re.fullmatch(r"[A-P](?:[1-9]|[12][0-9]|3[0-2])", sid):
                continue
            m_tr = re.search(r"'TerrainType',\s*\"([^\"]+)\"", blk)
            info = {
                "Mine": bool(re.search(r"'Mine',\s*true", blk)),
                "Guardpost": bool(re.search(r"'Guardpost',\s*true", blk)),
                "Hospital": bool(re.search(r"'Hospital',\s*true", blk)),
                "RepairShop": bool(re.search(r"'RepairShop',\s*true", blk)),
                "ShowCity": bool(re.search(r"'ShowCity',\s*true", blk)),
                "TerrainType": m_tr.group(1) if m_tr else "Savanna",
            }
            extra[sid] = info

    cp_start = items_text.find("PlaceObj('ModItemCampaignPreset'")
    cp_end = items_text.find("decorations =", cp_start)
    if cp_start != -1:
        scan_blocks(items_text[cp_start : cp_end if cp_end != -1 else len(items_text)])

    # ModItemSector overrides CampaignPreset
    for m in re.finditer(r"PlaceObj\('ModItemSector',\s*\{", items_text):
        st = m.start()
        en = items_text.find("PlaceObj('ModItem", st + 20)
        blk = items_text[st : en if en != -1 else len(items_text)]
        m_camp = re.search(r"'campaignId',\s*\"([^\"]+)\"", blk)
        if m_camp and m_camp.group(1) != "HotDiamonds":
            continue
        scan_blocks(blk)

    return extra, underground_ground_ids


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 2) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        test = f"{cur} {w}"
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines - 1:
                break
    remaining_idx = sum(len(l.split()) for l in lines)
    if len(lines) < max_lines:
        rest = " ".join(words[remaining_idx:])
        if draw.textlength(rest, font=font) <= max_w:
            lines.append(rest)
        else:
            # Ellipsize last line
            s = rest
            while len(s) > 2 and draw.textlength(s + "…", font=font) > max_w:
                s = s[:-1]
            lines.append(s.rstrip() + "…")
    return lines


def draw_hatched_rect(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    fill_rgba: tuple[int, int, int, int],
    hatch_rgba: tuple[int, int, int, int],
    step: int = 24,
    width: int = 3,
) -> None:
    draw.rectangle([x0, y0, x1, y1], fill=fill_rgba)
    w = x1 - x0
    h = y1 - y0
    # Diagonal lines from top-left to bottom-right clipped to rect
    for offset in range(-h, w + 1, step):
        p0x = x0 + max(0, offset)
        p0y = y0 + max(0, -offset)
        p1x = x0 + min(w, offset + h)
        p1y = y0 + min(h, w - offset)
        if p0x < p1x and p0y < p1y:
            draw.line([(p0x, p0y), (p1x, p1y)], fill=hatch_rgba, width=width)


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[int, int],
    p1: tuple[int, int],
    fill: tuple[int, int, int, int],
    width: int = 6,
    dash: int = 16,
    gap: int = 10,
) -> None:
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        draw.line(
            [(x0 + ux * pos, y0 + uy * pos), (x0 + ux * end, y0 + uy * end)],
            fill=fill,
            width=width,
        )
        pos += dash + gap


def draw_dashed_rect(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    fill: tuple[int, int, int, int],
    width: int = 4,
    dash: int = 16,
    gap: int = 10,
) -> None:
    draw_dashed_line(draw, (x0, y0), (x1, y0), fill, width, dash, gap)
    draw_dashed_line(draw, (x1, y0), (x1, y1), fill, width, dash, gap)
    draw_dashed_line(draw, (x1, y1), (x0, y1), fill, width, dash, gap)
    draw_dashed_line(draw, (x0, y1), (x0, y0), fill, width, dash, gap)


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    direction: str,
    color: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] = (10, 14, 20, 235),
    size: int = 18,
) -> None:
    """Draw a crisp directional triangle centered at (cx, cy) pointing in direction."""
    s = size
    h = int(size * 0.72)
    if direction == "North":
        pts = [(cx, cy - s), (cx - h, cy + h), (cx + h, cy + h)]
    elif direction == "South":
        pts = [(cx, cy + s), (cx - h, cy - h), (cx + h, cy - h)]
    elif direction == "East":
        pts = [(cx + s, cy), (cx - h, cy - h), (cx - h, cy + h)]
    else:  # West
        pts = [(cx - s, cy), (cx + h, cy - h), (cx + h, cy + h)]
    draw.polygon(pts, fill=color, outline=outline)


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    bg: tuple[int, int, int, int],
    fg: tuple[int, int, int, int] = (255, 255, 255, 250),
    border: tuple[int, int, int, int] | None = None,
    pad_x: int = 7,
    pad_y: int = 3,
    align_right: bool = False,
) -> tuple[int, int, int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    w = tw + pad_x * 2
    h = th + pad_y * 2
    x0 = (x - w) if align_right else x
    y0 = y
    x1 = x0 + w
    y1 = y0 + h
    draw.rounded_rectangle([x0, y0, x1, y1], radius=5, fill=bg, outline=border, width=1 if border else 0)
    draw.text((x0 + pad_x - bbox[0], y0 + pad_y - bbox[1]), text, fill=fg, font=font)
    return (x0, y0, x1, y1)


def draw_tactical_marker(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    direction: str,
    status: str,
) -> None:
    """Draw a per-edge tactical ExitZone/Entrance indicator inside a sector cell."""
    dark = (8, 12, 18, 245)
    if status == "ok":
        # Crisp mint-green diamond with dark casing
        r = 9
        pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
        pts_out = [(cx, cy - r - 2), (cx + r + 2, cy), (cx, cy + r + 2), (cx - r - 2, cy)]
        draw.polygon(pts_out, fill=dark)
        draw.polygon(pts, fill=(43, 255, 136, 250), outline=(220, 255, 235, 240))
    elif status == "ok_sea":
        # Sky-cyan filled circle for working sea landing Entrance
        r = 8
        draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=dark)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(45, 228, 255, 250), outline=(220, 250, 255, 240), width=2)
    elif status in ("warn", "partial"):
        # Vivid amber triangle pointing outward toward the border
        draw_arrow(draw, cx, cy, direction, (255, 208, 38, 255), outline=dark, size=11)
    elif status == "missing_sea":
        # Bright orange hollow ring (sea landing without Entrance on that shore)
        r = 9
        draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=dark)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(45, 24, 6, 220), outline=(255, 145, 24, 255), width=4)
    elif status == "missing":
        # High-visibility crimson-magenta X inside dark halo (missing ExitZone / Entrance on open land edge)
        r = 10
        draw.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], fill=(18, 6, 12, 235))
        draw.line([(cx - r + 2, cy - r + 2), (cx + r - 2, cy + r - 2)], fill=(255, 36, 92, 255), width=5)
        draw.line([(cx - r + 2, cy + r - 2), (cx + r - 2, cy - r + 2)], fill=(255, 36, 92, 255), width=5)
    elif status == "extra":
        # Subtle small gray ring (tactical ExitZone pointing into closed/blocked edge)
        r = 5
        draw.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=(12, 16, 22, 190))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(70, 80, 96, 175), outline=(185, 196, 214, 205), width=2)


def render_legend(width: int, stats: dict) -> Image.Image:
    h = 300
    panel = Image.new("RGB", (width, h), (14, 18, 26))
    draw = ImageDraw.Draw(panel)

    f_title = load_font(30, bold=True)
    f_head = load_font(22, bold=True)
    f_body = load_font(19, bold=False)
    f_pill = load_font(16, bold=True)

    # Top separator
    draw.line([(0, 0), (width, 0)], fill=(70, 90, 120), width=4)

    # Column layout across 8192 px (4 generous columns)
    col_x = [40, 2140, 4220, 6240]

    # --- Column 1: Title + Live Stats ---
    draw.text((col_x[0], 14), "GRAND CHIEN 3.0 — СЕКТОРЫ, ПЕРЕХОДЫ И ТАКТИЧЕСКИЕ ВХОДЫ", fill=(245, 248, 255), font=f_title)
    draw.text(
        (col_x[0], 54),
        f"Секторов: 512  |  Играбельных: {stats['playable']}  |  Water: {stats['water']}  |  Blocked: {stats['blocked']}  |  Подземелий (UG): {stats['ug']}",
        fill=(185, 200, 220),
        font=f_body,
    )
    draw.text(
        (col_x[0], 86),
        f"Этап 1 (Эрни): {stats['s1_fixed']} сект.  |  Этап 2 (материк/Чаячий): {stats['s2_fixed']} ключевых  |  Недостижимых: {stats['unreach']} ({stats['unreach_list']})",
        fill=(80, 240, 130),
        font=f_body,
    )
    draw.text(
        (col_x[0], 118),
        f"Асимметрии: BlockTravel={stats['asym_bt']}  |  River={stats['asym_btr']}  |  Roads={stats['asym_roads']}  |  Битых дорог={stats['bad_roads']}  |  Мёртвых портов={stats['dead_ports']}",
        fill=(255, 170, 90),
        font=f_body,
    )
    if stats.get("tac_enabled"):
        draw.text(
            (col_x[0], 150),
            f"Тактические входы: авторских={stats['tac_authored']} (OK={stats['tac_clean']}, крит.={stats['tac_crit']}: нет карты={stats['tac_no_map']}, нет ExitZone={stats['tac_no_exit']}, нет UG={stats['tac_no_ug']})",
            fill=(115, 245, 210),
            font=f_body,
        )
        draw.text(
            (col_x[0], 182),
            f"Предупреждений: мор.высадка без Entrance={stats['tac_no_sea']}  |  Карт-болванок (EmptyMap): {stats['tac_placeholders']}",
            fill=(255, 215, 110),
            font=f_body,
        )
    draw.text(
        (col_x[0], 216),
        "Источник: JAZZ Maps/items.lua + Maps/*/objects.lua.  Перегенерация: python docs/tools/render_sector_map.py",
        fill=(125, 140, 165),
        font=f_body,
    )

    # --- Column 2: Sector Types & Highlights ---
    draw.text((col_x[1], 14), "ТИПЫ И СТАТУСЫ СЕКТОРОВ", fill=(220, 232, 250), font=f_head)
    items_c2 = [
        ("blocked", "Blocked (непроходимый — штриховка, рельеф виден снизу)"),
        ("land_water", "Land and Water (бирюзовая рамка — берег / амфибийный)"),
        ("s1_fix", "Починено на Этапе 1 (изумрудная рамка + S1 FIX — Эрни)"),
        ("s2_fix", "Починено на Этапе 2 (лаймовая рамка + S2 FIX — материк)"),
        ("unreach", "Недостижимый сектор (пурпурная рамка + UNREACH)"),
        ("no_map", "Нет папки карты на диске (красный пунктир + NO MAP!)"),
    ]
    y = 48
    for kind, label in items_c2:
        sx0, sy0, sx1, sy1 = col_x[1], y, col_x[1] + 50, y + 26
        if kind == "blocked":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(55, 24, 28), outline=(220, 70, 70), width=2)
            draw.line([(sx0, sy1), (sx1, sy0)], fill=(220, 70, 70), width=2)
        elif kind == "land_water":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(22, 42, 54), outline=(0, 225, 255), width=3)
        elif kind == "s1_fix":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(20, 56, 34), outline=(46, 230, 107), width=4)
        elif kind == "s2_fix":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(38, 62, 20), outline=(170, 240, 55), width=4)
        elif kind == "unreach":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(56, 20, 68), outline=(224, 64, 251), width=4)
        elif kind == "no_map":
            draw.rectangle([sx0, sy0, sx1, sy1], fill=(82, 12, 24), outline=(255, 36, 82), width=4)
        draw.text((sx1 + 14, y + 2), label, fill=(225, 232, 242), font=f_body)
        y += 33

    # --- Column 3: Transitions & Borders ---
    draw.text((col_x[2], 14), "ДОСТУПНОСТЬ ПЕРЕХОДОВ (ГРАНИЦЫ)", fill=(220, 232, 250), font=f_head)
    y = 48
    draw.line([(col_x[2], y + 13), (col_x[2] + 54, y + 13)], fill=(255, 36, 36), width=8)
    draw.text((col_x[2] + 68, y + 1), "BlockTravel (стена в обе стороны)", fill=(225, 232, 242), font=f_body)
    y += 33
    draw.line([(col_x[2], y + 13), (col_x[2] + 54, y + 13)], fill=(255, 36, 36), width=5)
    draw_arrow(draw, col_x[2] + 27, y + 13, "North", (50, 255, 106), size=11)
    draw.text((col_x[2] + 68, y + 1), "Односторонний пляж высадки (N1→M1, N5→M5)", fill=(225, 232, 242), font=f_body)
    y += 33
    draw.line([(col_x[2], y + 13), (col_x[2] + 54, y + 13)], fill=(255, 115, 0), width=6)
    draw_arrow(draw, col_x[2] + 27, y + 13, "East", (255, 210, 40), size=10)
    draw.text((col_x[2] + 68, y + 1), "Асимметричный BlockTravel (односторонняя стена)", fill=(225, 232, 242), font=f_body)
    y += 33
    draw_dashed_line(draw, (col_x[2], y + 13), (col_x[2] + 54, y + 13), (0, 195, 255), width=6, dash=11, gap=5)
    draw.text((col_x[2] + 68, y + 1), "BlockTravelRiver (речной барьер)", fill=(225, 232, 242), font=f_body)
    y += 33
    draw.line([(col_x[2], y + 13), (col_x[2] + 54, y + 13)], fill=(255, 214, 60), width=8)
    draw.text((col_x[2] + 68, y + 1), "Дорога (жёлтая перемычка; ✕ = битая)", fill=(225, 232, 242), font=f_body)
    y += 33
    draw.line([(col_x[2], y + 12), (col_x[2] + 24, y + 12)], fill=(0, 245, 212), width=7)
    draw_dashed_line(draw, (col_x[2] + 30, y + 12), (col_x[2] + 54, y + 12), (110, 235, 255), width=6, dash=7, gap=4)
    draw.text((col_x[2] + 68, y + 1), "Выход порта в море (сплошной = открыт, пунктир = LOCK)", fill=(225, 232, 242), font=f_body)

    # --- Column 4: Badges ---
    draw.text((col_x[3], 14), "БЕЙДЖИ ОБЪЕКТОВ И ТАКТИЧЕСКИХ ПРОВЕРОК", fill=(220, 232, 250), font=f_head)
    badges_spec = [
        ("PORT / LOCK", (0, 145, 175), "Открытый / закрытый порт (квест)"),
        ("AIM / MINE / OP", (165, 95, 20), "Высадка AIM / Шахта / Аванпост"),
        ("TAC! / NO MAP!", (215, 24, 72), "Нет ExitZone/Entrance или папки карты"),
        ("UG! / SEA! / 2DIR", (205, 118, 12), "Нет люка UG / мор. Entrance / мульти-вход"),
        ("EMPTY", (82, 92, 112), "Карта-болванка (EmptyMap)"),
        ("HOSP / REP / UG", (95, 65, 175), "Госпиталь / Ремонт / Есть подземелье"),
    ]
    y = 48
    for tag, col, desc in badges_spec:
        draw_pill(draw, col_x[3], y, tag, f_pill, bg=col, border=(255, 255, 255), pad_x=6, pad_y=2)
        draw.text((col_x[3] + 188, y + 1), desc, fill=(225, 232, 242), font=f_body)
        y += 33

    # --- Bottom full-width tactical markers legend strip ---
    if stats.get("tac_enabled"):
        draw.line([(40, 252), (width - 40, 252)], fill=(55, 72, 98), width=2)
        draw.text((40, 264), "СЛОЙ ТАКТИЧЕСКИХ ВХОДОВ (внутри края сектора, из objects.lua):", fill=(155, 238, 220), font=f_head)
        tx = 770
        ty = 276
        legend_tac = [
            ("ok", "Сухопутн. ExitZone + Entrance OK"),
            ("ok_sea", "Морская высадка Entrance OK"),
            ("missing", "НЕТ ExitZone / Entrance на открытом переходе!"),
            ("missing_sea", "Морская высадка без Entrance на берегу"),
            ("warn", "MULTI_DIR / частичный вход"),
            ("extra", "Лишний ExitZone в Blocked/Water"),
        ]
        for st, lbl in legend_tac:
            draw_tactical_marker(draw, tx, ty, "North", st)
            draw.text((tx + 18, ty - 11), lbl, fill=(230, 238, 248), font=f_body)
            tx += int(draw.textlength(lbl, font=f_body)) + 58

    return panel


def main() -> int:
    parser = argparse.ArgumentParser(description="Render annotated Grand Chien 3.0 sector map.")
    default_mod_dir = Path(__file__).resolve().parents[2]
    parser.add_argument("--mod-dir", type=Path, default=default_mod_dir)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--no-tactical", action="store_true", help="Skip tactical objects.lua entrances overlay")
    parser.add_argument("--ja3-packs", type=Path, default=None, help="Optional path to vanilla JA3 Packs/Maps dir (or env JA3_MAPS_PACKS)")
    args = parser.parse_args()

    mod_dir = args.mod_dir.resolve()
    out_dir = (args.out_dir or (mod_dir / ".tmp")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    ja3_packs = args.ja3_packs or (Path(os.environ["JA3_MAPS_PACKS"]) if os.environ.get("JA3_MAPS_PACKS") else None)
    if ja3_packs is not None and not ja3_packs.is_dir():
        ja3_packs = None

    items_path = mod_dir / "items.lua"
    map_path = mod_dir / "Images" / "GrandChien2.png"
    items_text = items_path.read_text(encoding="utf-8", errors="replace")

    effective, campaign_sectors, mod_sectors, mod_duplicates, mod_missing_sat_obj = vsg.load_sectors(items_text)
    global_issues = vsg.check_global_graph(effective, campaign_sectors, mod_sectors, mod_duplicates, mod_missing_sat_obj)
    extra_meta, ug_grounds = parse_extra_sector_meta(items_text)

    tac_results: dict[str, dict] = {}
    tac_summary: dict | None = None
    if not args.no_tactical:
        tac_results = ate.audit_all_sectors(mod_dir, effective, ug_grounds=ug_grounds, ja3_packs_dir=ja3_packs)
        tac_summary = ate.summarize_audit(tac_results)

    unreachable_set = set(global_issues["unreachable_with_unlocked_ports"])
    dead_port_set = set(global_issues["inland_dead_port"])

    # Load base satellite map
    base = Image.open(map_path).convert("RGBA")
    img_w, img_h = base.size
    if (img_w, img_h) != (8192, 4096):
        print(f"WARN: unexpected GrandChien2.png size {base.size}, scaling grid proportionally")

    xs = [mul_div_round(c * SECTOR_W, img_w, MAP_W) for c in range(COLS + 1)]
    ys = [mul_div_round(r * SECTOR_H, img_h, MAP_H) for r in range(ROWS + 1)]
    xs[-1] = min(xs[-1], img_w - 1)
    ys[-1] = min(ys[-1], img_h - 1)

    # Layer 1: Cell fills & frames
    fill_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(fill_layer)

    for r in range(ROWS):
        y0, y1 = ys[r], ys[r + 1]
        for c in range(COLS):
            x0, x1 = xs[c], xs[c + 1]
            sid = f"{LETTERS[r]}{c + 1}"
            s = effective[sid]
            p = s["Passability"]

            if p == "Blocked":
                draw_hatched_rect(
                    fdraw, x0 + 2, y0 + 2, x1 - 2, y1 - 2,
                    fill_rgba=(28, 12, 18, 118),
                    hatch_rgba=(220, 62, 62, 100),
                    step=26,
                    width=3,
                )
            elif p == "Water":
                if sid in STAGE2_WATER_ON_LAND or s["Map"]:
                    draw_hatched_rect(
                        fdraw, x0 + 2, y0 + 2, x1 - 2, y1 - 2,
                        fill_rgba=(75, 48, 8, 92),
                        hatch_rgba=(255, 175, 20, 125),
                        step=24,
                        width=3,
                    )
                else:
                    fdraw.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=(8, 45, 78, 34))
            elif p == "Land and Water":
                fdraw.rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=(0, 225, 255, 185), width=4)

            if sid in STAGE1_FIXED_SECTORS:
                fdraw.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=(25, 190, 85, 36), outline=(46, 235, 110, 240), width=5)
            elif sid in STAGE2_FIXED_SECTORS:
                fdraw.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=(130, 210, 40, 24), outline=(170, 240, 55, 220), width=4)

            if sid in unreachable_set:
                fdraw.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], fill=(170, 35, 220, 48))
                draw_dashed_rect(fdraw, x0 + 7, y0 + 7, x1 - 7, y1 - 7, fill=(230, 80, 255, 245), width=5, dash=18, gap=9)

            tr = tac_results.get(sid)
            if tr and tr.get("origin") == "missing_map_folder":
                fdraw.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], fill=(160, 12, 34, 72))
                draw_dashed_rect(fdraw, x0 + 7, y0 + 7, x1 - 7, y1 - 7, fill=(255, 36, 82, 250), width=5, dash=14, gap=8)

    # Layer 2: Base grid lines
    grid_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grid_layer)
    x_min, x_max, y_min, y_max = xs[0], xs[-1], ys[0], ys[-1]
    for x in xs:
        gdraw.line([(x, y_min), (x, y_max)], fill=(8, 12, 18, 120), width=3)
        gdraw.line([(x, y_min), (x, y_max)], fill=(235, 242, 255, 125), width=1)
    for y in ys:
        gdraw.line([(x_min, y), (x_max, y)], fill=(8, 12, 18, 120), width=3)
        gdraw.line([(x_min, y), (x_max, y)], fill=(235, 242, 255, 125), width=1)

    # Layer 3: Edges (BlockTravel, BlockTravelRiver, Roads, Port exits)
    edge_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    edraw = ImageDraw.Draw(edge_layer)

    def draw_edge_bar(
        is_vertical: bool,
        coord: int,
        s0: int,
        s1: int,
        offset: int,
        color: tuple[int, int, int, int],
        width: int,
        dashed: bool = False,
    ) -> None:
        margin = 18
        a0, a1 = s0 + margin, s1 - margin
        if is_vertical:
            p0, p1 = (coord + offset, a0), (coord + offset, a1)
        else:
            p0, p1 = (a0, coord + offset), (a1, coord + offset)
        # Dark casing for contrast
        if not dashed:
            edraw.line([p0, p1], fill=(10, 12, 18, 210), width=width + 4)
            edraw.line([p0, p1], fill=color, width=width)
        else:
            draw_dashed_line(edraw, p0, p1, (10, 12, 18, 210), width=width + 4, dash=16, gap=10)
            draw_dashed_line(edraw, p0, p1, color, width=width, dash=16, gap=10)

    def draw_cross_marker(cx: int, cy: int, color: tuple[int, int, int, int], r: int = 10) -> None:
        edraw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=(10, 12, 18, 235), width=7)
        edraw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=(10, 12, 18, 235), width=7)
        edraw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=color, width=4)
        edraw.line([(cx - r, cy + r), (cx + r, cy - r)], fill=color, width=4)

    for r in range(ROWS):
        for c in range(COLS):
            sid = f"{LETTERS[r]}{c + 1}"
            s = effective[sid]
            for d in ("East", "South"):
                nid = vsg.neighbor_id(sid, d)
                if not nid:
                    continue
                nb = effective[nid]
                opp = OPP[d]

                is_vert = (d == "East")
                coord = xs[c + 1] if is_vert else ys[r + 1]
                span0 = ys[r] if is_vert else xs[c]
                span1 = ys[r + 1] if is_vert else xs[c + 1]
                mid_x = coord if is_vert else (span0 + span1) // 2
                mid_y = (span0 + span1) // 2 if is_vert else coord

                # 1. Roads
                ab_rd = d in s["Roads"]
                ba_rd = opp in nb["Roads"]
                if ab_rd or ba_rd:
                    ab_bt = d in s["BlockTravel"]
                    ba_bt = opp in nb["BlockTravel"]
                    bad_target = (
                        s["Passability"] in ("Water", "Blocked")
                        or nb["Passability"] in ("Water", "Blocked")
                        or (ab_rd and ab_bt)
                        or (ba_rd and ba_bt)
                    )
                    if bad_target:
                        draw_cross_marker(mid_x, mid_y, (255, 55, 195, 250), r=11)
                    elif ab_rd and ba_rd:
                        # Valid symmetric highway connector
                        if is_vert:
                            p0, p1 = (mid_x - 22, mid_y), (mid_x + 22, mid_y)
                        else:
                            p0, p1 = (mid_x, mid_y - 22), (mid_x, mid_y + 22)
                        edraw.line([p0, p1], fill=(15, 12, 6, 225), width=14)
                        edraw.line([p0, p1], fill=(255, 214, 60, 240), width=8)
                    else:
                        # Asymmetric 1-way road
                        open_dir = d if ab_rd else opp
                        draw_arrow(edraw, mid_x, mid_y, open_dir, (255, 190, 40, 235), size=13)

                # 2. Port sea exit indicator (Port <-> adjacent Water, not blocked)
                port_exit = None
                if s["Port"] and nb["Passability"] == "Water":
                    port_exit = (s, d, opp, nb)
                elif nb["Port"] and s["Passability"] == "Water":
                    port_exit = (nb, opp, d, s)
                if port_exit:
                    ps, pdir, wopp, ws = port_exit
                    if (
                        pdir not in ps["BlockTravel"]
                        and pdir not in ps["BlockTravelRiver"]
                        and wopp not in ws["BlockTravel"]
                    ):
                        is_locked = ps["PortLocked"]
                        col = (115, 235, 255, 240) if is_locked else (0, 245, 212, 250)
                        if is_vert:
                            p0, p1 = (mid_x - 24, mid_y), (mid_x + 24, mid_y)
                        else:
                            p0, p1 = (mid_x, mid_y - 24), (mid_x, mid_y + 24)
                        if is_locked:
                            draw_dashed_line(edraw, p0, p1, (10, 14, 22, 235), width=13, dash=10, gap=6)
                            draw_dashed_line(edraw, p0, p1, col, width=7, dash=10, gap=6)
                        else:
                            edraw.line([p0, p1], fill=(10, 14, 22, 235), width=14)
                            edraw.line([p0, p1], fill=col, width=8)
                        draw_arrow(
                            edraw,
                            mid_x + (19 if pdir == "East" else -19 if pdir == "West" else 0),
                            mid_y + (19 if pdir == "South" else -19 if pdir == "North" else 0),
                            pdir,
                            col,
                            size=14,
                        )

                # 3. BlockTravel
                ab_bt = d in s["BlockTravel"]
                ba_bt = opp in nb["BlockTravel"]
                if ab_bt and ba_bt:
                    draw_edge_bar(is_vert, coord, span0, span1, 0, (255, 36, 36, 245), width=9, dashed=False)
                elif ab_bt or ba_bt:
                    one_way_key = (sid, d) if ab_bt else (nid, opp)
                    open_dir = opp if ab_bt else d
                    blocked_side_offset = -5 if ab_bt else 5
                    if one_way_key in vsg.ALLOWED_ONE_WAY_BLOCK_TRAVEL:
                        draw_edge_bar(is_vert, coord, span0, span1, blocked_side_offset, (255, 36, 36, 240), width=7, dashed=False)
                        draw_arrow(edraw, mid_x, mid_y, open_dir, (50, 255, 106, 255), size=18)
                    else:
                        draw_edge_bar(is_vert, coord, span0, span1, blocked_side_offset, (255, 115, 0, 245), width=8, dashed=False)
                        draw_arrow(edraw, mid_x, mid_y, open_dir, (255, 215, 40, 250), size=15)

                # 4. BlockTravelRiver
                ab_btr = d in s["BlockTravelRiver"]
                ba_btr = opp in nb["BlockTravelRiver"]
                if ab_btr or ba_btr:
                    has_bt = ab_bt or ba_bt
                    river_offset = 8 if has_bt else 0
                    if ab_btr and ba_btr:
                        draw_edge_bar(is_vert, coord, span0, span1, river_offset, (0, 200, 255, 240), width=7, dashed=True)
                    else:
                        open_dir = opp if ab_btr else d
                        side_off = (-6 if ab_btr else 6) if not has_bt else river_offset
                        draw_edge_bar(is_vert, coord, span0, span1, side_off, (40, 225, 255, 240), width=7, dashed=True)
                        draw_arrow(edraw, mid_x + (16 if not is_vert else 0), mid_y + (16 if is_vert else 0), open_dir, (80, 235, 255, 250), size=12)

    # Layer 3.5: Tactical entrances/exits from objects.lua (inset inside each playable cell)
    tactical_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    tacdraw = ImageDraw.Draw(tactical_layer)
    if tac_results:
        for r in range(ROWS):
            y0, y1 = ys[r], ys[r + 1]
            cy = (y0 + y1) // 2
            for c in range(COLS):
                x0, x1 = xs[c], xs[c + 1]
                cx = (x0 + x1) // 2
                sid = f"{LETTERS[r]}{c + 1}"
                tr = tac_results.get(sid)
                if not tr or not tr.get("sides"):
                    continue
                pos_map = {
                    "North": (cx, y0 + 18),
                    "East": (x1 - 18, cy),
                    "South": (cx, y1 - 16),
                    "West": (x0 + 18, cy),
                }
                for d, (mx, my) in pos_map.items():
                    sd = tr["sides"].get(d)
                    if not sd:
                        continue
                    st = sd["status"]
                    if st != "closed":
                        draw_tactical_marker(tacdraw, mx, my, d, st)

    # Layer 4: Text labels & POI badges
    text_layer = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(text_layer)

    font_id = load_font(30, bold=True)
    font_name = load_font(19, bold=True)
    font_sub = load_font(17, bold=True)
    font_badge = load_font(15, bold=True)

    for r in range(ROWS):
        y0, y1 = ys[r], ys[r + 1]
        for c in range(COLS):
            x0, x1 = xs[c], xs[c + 1]
            sid = f"{LETTERS[r]}{c + 1}"
            s = effective[sid]
            p = s["Passability"]
            meta = extra_meta.get(sid, {})

            # Top-left ID badge color by primary status
            if sid in STAGE1_FIXED_SECTORS:
                id_bg = (18, 128, 56, 235)
                id_border = (120, 255, 165, 240)
            elif sid in STAGE2_FIXED_SECTORS:
                id_bg = (72, 122, 18, 230)
                id_border = (185, 248, 85, 235)
            elif sid in unreachable_set:
                id_bg = (135, 24, 170, 235)
                id_border = (245, 150, 255, 240)
            elif p == "Blocked":
                id_bg = (95, 22, 26, 215)
                id_border = (240, 100, 100, 190)
            elif p == "Water":
                id_bg = (12, 52, 92, 190)
                id_border = (95, 195, 255, 175)
            elif p == "Land and Water":
                id_bg = (10, 74, 96, 225)
                id_border = (0, 230, 255, 220)
            else:
                id_bg = (18, 24, 34, 215)
                id_border = (230, 236, 248, 170)

            draw_pill(tdraw, x0 + 10, y0 + 10, sid, font_id, bg=id_bg, border=id_border, pad_x=8, pad_y=3)

            # Compact Russian terrain tag under top-left ID pill on playable sectors
            if p in ("Land", "Land and Water"):
                terr_ru = {
                    "Savanna": "САВ",
                    "Jungle": "ДЖН",
                    "Highlands": "ГОР",
                    "Wasteland": "ПУС",
                    "Farmland": "ПОЛ",
                    "Swamp": "БОЛ",
                    "Urban": "ГОРД",
                }.get(meta.get("TerrainType", "Savanna"), "САВ")
                draw_pill(
                    tdraw, x0 + 10, y0 + 50, terr_ru, font_badge,
                    bg=(18, 34, 48, 210), fg=(175, 232, 255, 245), border=(110, 190, 230, 170), pad_x=5, pad_y=2
                )

            # Top-right stacked status & POI badges
            badges: list[tuple[str, tuple[int, int, int, int]]] = []
            if sid in STAGE1_FIXED_SECTORS:
                badges.append(("S1 FIX", (20, 155, 65, 235)))
            elif sid in STAGE2_FIXED_SECTORS:
                badges.append(("S2 FIX", (92, 152, 22, 235)))
            if sid in unreachable_set:
                badges.append(("UNREACH", (175, 25, 210, 240)))

            tr = tac_results.get(sid)
            if tr:
                if tr.get("origin") == "missing_map_folder":
                    badges.append(("NO MAP!", (220, 18, 56, 250)))
                elif tr.get("is_placeholder"):
                    if "NO_UG_EXIT" in tr.get("issues", []):
                        badges.append(("UG!", (210, 75, 16, 240)))
                    badges.append(("EMPTY", (78, 88, 108, 225)))
                elif tr.get("format") != "unavailable":
                    iss = tr.get("issues", [])
                    has_surface_crit = any(
                        sd["status"] in ("missing", "partial") for sd in tr.get("sides", {}).values()
                    )
                    has_ug_crit = "NO_UG_EXIT" in iss
                    has_sea_warn = any(sd["status"] == "missing_sea" for sd in tr.get("sides", {}).values())
                    has_multidir = any(x.startswith("MULTI_DIR(") for x in iss)
                    if has_surface_crit:
                        badges.append(("TAC!", (215, 22, 72, 245)))
                    if has_ug_crit:
                        badges.append(("UG!", (205, 82, 16, 240)))
                    if has_multidir:
                        badges.append(("2DIR", (200, 145, 12, 240)))
                    if has_sea_warn and not has_surface_crit:
                        badges.append(("SEA!", (215, 115, 14, 240)))

            if s["Port"]:
                if sid in dead_port_set:
                    badges.append(("DEAD PORT!", (210, 24, 36, 245)))
                elif s["PortLocked"]:
                    badges.append(("PORT LOCK", (195, 128, 10, 240)))
                else:
                    badges.append(("PORT", (0, 155, 185, 240)))
            if s["CanBeUsedForArrival"]:
                badges.append(("AIM", (35, 118, 220, 235)))

            if p == "Water" and s["Map"]:
                badges.append(("W+MAP", (215, 125, 10, 245)))
            elif sid in STAGE2_WATER_ON_LAND and p == "Water":
                badges.append(("W?->BLK", (205, 110, 10, 235)))

            if meta.get("Mine"):
                badges.append(("MINE", (175, 120, 15, 235)))
            if meta.get("Guardpost"):
                badges.append(("OP", (195, 58, 25, 235)))
            if meta.get("Hospital"):
                badges.append(("HOSP", (190, 35, 75, 235)))
            if meta.get("RepairShop"):
                badges.append(("REP", (70, 115, 165, 235)))
            if sid in ug_grounds:
                badges.append(("UG", (115, 65, 200, 235)))

            # Render up to 6 badges cleanly in top-right (avoid North tactical icon around cell center)
            by = y0 + 10
            bx_right = x1 - 10
            row_h = 0
            cur_x = bx_right
            for idx, (btxt, bcol) in enumerate(badges[:6]):
                bb = tdraw.textbbox((0, 0), btxt, font=font_badge)
                bw = (bb[2] - bb[0]) + 12
                bh = (bb[3] - bb[1]) + 6
                min_x_row = (x0 + 148) if (tac_results and by < y0 + 34) else (x0 + 102)
                if idx > 0 and (cur_x - bw - 4) < min_x_row:
                    by += row_h + 4
                    cur_x = bx_right
                    row_h = 0
                if by + bh > y1 - 88:
                    break
                draw_pill(
                    tdraw, cur_x, by, btxt, font_badge,
                    bg=bcol, border=(255, 255, 255, 190), pad_x=6, pad_y=2, align_right=True
                )
                cur_x -= bw + 4
                row_h = max(row_h, bh)

            # Bottom sector name bar (shifted up slightly on playable cells with South tactical marker)
            has_south_tac = bool(
                tr and tr.get("sides", {}).get("South", {}).get("status", "closed") != "closed"
            )
            dn = (s["display_name"] or "").strip()
            generic_water = p == "Water" and dn in ("", "Sea", "River", "Море", "Река") and not s["Map"]
            if p == "Blocked" and not dn:
                draw_pill(
                    tdraw, (x0 + x1) // 2 - 30, y1 - 36, "БЛОК", font_sub,
                    bg=(45, 14, 18, 185), fg=(255, 150, 150, 230), pad_x=7, pad_y=2
                )
            elif generic_water:
                tag = dn.upper() if dn else "ВОДА"
                tw = int(tdraw.textlength(tag, font=font_badge))
                tdraw.text(((x0 + x1 - tw) // 2, y1 - 30), tag, fill=(175, 225, 255, 165), font=font_badge)
            else:
                label_text = dn if dn else (f"[{s['Map']}]" if s["Map"] else p)
                is_empty_name = (label_text == "Пусто")
                lines = wrap_text(tdraw, label_text, font_name, max_w=(x1 - x0 - 24), max_lines=2)
                if lines:
                    line_h = 22
                    box_h = len(lines) * line_h + 10
                    by1 = (y1 - 30) if has_south_tac else (y1 - 10)
                    by0 = by1 - box_h
                    tdraw.rounded_rectangle(
                        [x0 + 10, by0, x1 - 10, by1],
                        radius=6,
                        fill=(48, 34, 8, 205) if is_empty_name else (10, 14, 22, 195),
                        outline=(255, 200, 60, 220) if is_empty_name else (255, 255, 255, 85),
                        width=2 if is_empty_name else 1,
                    )
                    ty = by0 + 4
                    for ln in lines:
                        lw = int(tdraw.textlength(ln, font=font_name))
                        tx = x0 + (x1 - x0 - lw) // 2
                        tdraw.text(
                            (tx, ty), ln,
                            fill=(255, 225, 110, 250) if is_empty_name else (248, 250, 255, 250),
                            font=font_name,
                        )
                        ty += line_h

    # Composite all layers
    composed = base
    for layer in (fill_layer, grid_layer, edge_layer, tactical_layer, text_layer):
        composed = Image.alpha_composite(composed, layer)
    map_rgb = composed.convert("RGB")

    # Stats for legend
    stats = {
        "playable": sum(1 for s in effective.values() if s["Passability"] in ("Land", "Land and Water")),
        "water": sum(1 for s in effective.values() if s["Passability"] == "Water"),
        "blocked": sum(1 for s in effective.values() if s["Passability"] == "Blocked"),
        "ug": len(ug_grounds),
        "s1_fixed": len(STAGE1_FIXED_SECTORS),
        "s2_fixed": len(STAGE2_FIXED_SECTORS),
        "unreach": len(unreachable_set),
        "unreach_list": ", ".join(sorted(unreachable_set, key=vsg.sector_coords)) if unreachable_set else "нет",
        "dead_ports": len(dead_port_set),
        "water_on_land": sum(1 for sid in STAGE2_WATER_ON_LAND if effective[sid]["Passability"] == "Water"),
        "asym_bt": len(global_issues["asymmetric_block_travel"]),
        "asym_btr": len(global_issues["asymmetric_block_travel_river"]),
        "asym_roads": len(global_issues["asymmetric_roads"]),
        "bad_roads": len(global_issues["invalid_road_target"]),
        "redund_rb": len(global_issues["redundant_block_travel_river"]),
        "tac_enabled": bool(tac_summary),
        "tac_authored": tac_summary["authored"]["total"] if tac_summary else 0,
        "tac_clean": tac_summary["authored"]["clean"] if tac_summary else 0,
        "tac_crit": tac_summary["authored"]["critical"] if tac_summary else 0,
        "tac_no_map": tac_summary["authored"]["missing_map_folder"] if tac_summary else 0,
        "tac_no_exit": tac_summary["authored"]["missing_land_exit"] if tac_summary else 0,
        "tac_no_ug": tac_summary["authored"]["missing_ug_exit"] if tac_summary else 0,
        "tac_no_sea": tac_summary["authored"]["missing_sea_entr"] if tac_summary else 0,
        "tac_placeholders": tac_summary["placeholders"]["total"] if tac_summary else 0,
    }

    legend = render_legend(img_w, stats)
    full_canvas = Image.new("RGB", (img_w, img_h + legend.height), (14, 18, 26))
    full_canvas.paste(map_rgb, (0, 0))
    full_canvas.paste(legend, (0, img_h))

    full_png = out_dir / "GrandChien_sectors_full_8192x4396.png"
    full_canvas.save(full_png, optimize=False, compress_level=4)
    print(f"Saved full PNG: {full_png} ({full_png.stat().st_size / (1024 * 1024):.1f} MB)")

    half_jpg = out_dir / "GrandChien_sectors_4096x2198.jpg"
    full_canvas.resize((img_w // 2, (img_h + legend.height) // 2), Image.Resampling.LANCZOS).save(
        half_jpg, quality=92, subsampling=0
    )
    print(f"Saved preview JPG: {half_jpg} ({half_jpg.stat().st_size / (1024 * 1024):.1f} MB)")

    # Native 1:1 Ernie Island crop (rows H..N => indices 7..14, cols 1..8 => indices 0..8)
    ernie_crop = map_rgb.crop((xs[0], ys[7], xs[8], ys[14]))
    ernie_png = out_dir / "GrandChien_ernie_crop_1to1.png"
    ernie_crop.save(ernie_png, optimize=False, compress_level=4)
    print(f"Saved Ernie 1:1 crop: {ernie_png} ({ernie_png.stat().st_size / (1024 * 1024):.1f} MB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
