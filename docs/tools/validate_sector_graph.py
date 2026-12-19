#!/usr/bin/env python3
"""Validate JAZZ Maps satellite sector graph, ports, directional symmetry, and Ernie contract.

Parses ``JAZZ Maps/items.lua`` (both ``ModItemCampaignPreset`` HotDiamonds and
``ModItemSector`` overrides) plus ``metadata.lua`` and checks:

1. Ernie & vanilla-shortcuts contract (``--scope ernie`` / ``--scope all``):
   - ``Code/System_JAZZ_DisableVanillaShortcuts.lua`` exists and is registered
     in ``items.lua`` (``ModItemCode``) and ``metadata.lua`` (``code``).
   - Ernie ports ``I5``, ``L1``, ``M6`` are ``Passability = "Land and Water"``,
     ``Port = true``, ``PortLocked = true``, have an open adjacent ``Water``
     sector, and are all unlocked in ``02_LiberateErnie`` via ``SectorSetPort``.
   - South Ernie coast (``N1..N6 <-> M1..M6``):
       * ``N1 -> M1`` open, ``M1 -> N1`` blocked (one-way landing beach).
       * ``N2 <-> M2``, ``N3 <-> M3``, ``N4 <-> M4`` blocked both ways.
       * ``N5 -> M5`` open, ``M5 -> N5`` blocked (one-way landing beach).
       * ``N6 <-> M6`` open both ways (port sea access).
   - ``L1, L2, L3, L5 <-> M1, M2, M3, M5`` blocked symmetrically without
     redundant ``BlockTravelRiver`` on already ``BlockTravel``-blocked edges.
   - Starting at ``M1`` with locked ports: Ernie playable sectors are reachable
     on foot and squads cannot leak out into the sea before ``02_LiberateErnie``.
   - ``ModItemSector`` and ``CampaignPreset`` stay in sync on routing fields.

2. Global 512-sector graph checks (``--scope all``):
   - Port validity: ``Port == true`` requires ``Passability == "Land and Water"``
     and at least one unblocked adjacent ``Water`` sector.
   - Playable sectors (``Land`` / ``Land and Water``) must have a non-empty ``Map``.
   - Symmetry of ``BlockTravel``, ``BlockTravelRiver``, and ``Roads`` (with an
     explicit allowlist for intentional one-way landing beaches).
   - Road sanity: no roads into ``Water`` / ``Blocked`` / off-map or colliding
     with ``BlockTravel``.
   - Redundant ``BlockTravelRiver`` on edges already blocked by ``BlockTravel``.
   - Full-map reachability from ``M1`` with all ports unlocked.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path

LETTERS = "ABCDEFGHIJKLMNOP"
ROWS = 16
COLS = 32
DIRS = {
    "North": (-1, 0),
    "South": (1, 0),
    "East": (0, 1),
    "West": (0, -1),
}
OPP = {"North": "South", "South": "North", "East": "West", "West": "East"}

# Intentional one-way landing beaches: (land_sector, dir_to_sea) where
# land -> sea is blocked by BlockTravel, while sea -> land stays open.
ALLOWED_ONE_WAY_BLOCK_TRAVEL = {
    ("K2", "West"),   # K1 -> K2 landing open; K2 -> K1 blocked (no port)
    ("M1", "South"),  # N1 -> M1 landing open; M1 -> N1 blocked (no port)
    ("M5", "South"),  # N5 -> M5 landing open; M5 -> N5 blocked (no port)
}

# Playable WIP sectors intentionally sealed off from neighbors until authored.
INTENTIONALLY_SEALED_WIP_SECTORS = {
    "M22",  # River approach L22<->M22 sealed until M22 location is built
}

CRITICAL_SYNC_FIELDS = (
    "Map",
    "Passability",
    "Port",
    "PortLocked",
    "PricePerTile",
    "BlockTravel",
    "BlockTravelRiver",
    "Roads",
)

ERNIE_SOUTH_COAST_EXPECTED = {
    # (sea_id, land_id): (sea_to_land_blocked, land_to_sea_blocked)
    ("N1", "M1"): (False, True),
    ("N2", "M2"): (True, True),
    ("N3", "M3"): (True, True),
    ("N4", "M4"): (True, True),
    ("N5", "M5"): (False, True),
    ("N6", "M6"): (False, False),
}

ERNIE_NORTH_EAST_COAST_EXPECTED = {
    # (sea_id, sea_dir, land_id, land_dir): (sea_to_land_blocked, land_to_sea_blocked)
    ("H2", "South", "I2", "North"): (True, True),
    ("H3", "South", "I3", "North"): (True, True),
    ("H4", "South", "I4", "North"): (True, True),
    ("H5", "South", "I5", "North"): (False, False),
    ("H6", "South", "I6", "North"): (True, True),
    ("H7", "South", "I7", "North"): (True, True),
    ("I8", "West", "I7", "East"): (True, True),
    ("K8", "West", "K7", "East"): (True, True),
    ("L8", "West", "L7", "East"): (True, True),
    ("M7", "North", "L7", "South"): (True, True),
}

ERNIE_LOCKED_PORTS = ("I5", "L1", "M6")
ERNIE_SCOPED_SECTORS = {
    "I1", "I2", "I3", "I4", "I5", "I6",
    "J1", "J2", "J3", "J4", "J5", "J6",
    "K1", "K2", "K3", "K4", "K5", "K6",
    "L1", "L2", "L3", "L4", "L5", "L6",
    "M1", "M2", "M3", "M4", "M5", "M6",
    "N1", "N2", "N3", "N4", "N5", "N6",
}


def sector_coords(sid: str) -> tuple[int, int]:
    return LETTERS.index(sid[0]), int(sid[1:]) - 1


def neighbor_id(sid: str, direction: str) -> str | None:
    r, c = sector_coords(sid)
    dr, dc = DIRS[direction]
    nr, nc = r + dr, c + dc
    if 0 <= nr < ROWS and 0 <= nc < COLS:
        return f"{LETTERS[nr]}{nc + 1}"
    return None


def parse_dir_prop(blk: str, prop: str) -> set[str]:
    """Return set of directions that are true in a Lua set(...) or table."""
    res: set[str] = set()
    # Case 1: 'Prop', set( "North", "South" ),
    m_set_list = re.search(rf"'{prop}',\s*set\(\s*([^\{{\)]*)\)", blk)
    if m_set_list:
        for d in re.findall(r'"(North|South|East|West)"', m_set_list.group(1)):
            res.add(d)
        return res
    # Case 2: 'Prop', set({ North = true, East = false }),
    m_set_tbl = re.search(rf"'{prop}',\s*set\(\{{(.*?)\}}\)", blk, re.S)
    if m_set_tbl:
        for d, v in re.findall(r"(North|South|East|West)\s*=\s*(true|false)", m_set_tbl.group(1)):
            if v == "true":
                res.add(d)
        return res
    # Case 3: 'Prop', { North = true, East = false },
    m_tbl = re.search(rf"'{prop}',\s*\{{(.*?)\}}", blk, re.S)
    if m_tbl:
        for d, v in re.findall(r"(North|South|East|West)\s*=\s*(true|false)", m_tbl.group(1)):
            if v == "true":
                res.add(d)
        return res
    return res


def parse_satellite_sector(blk: str, source: str) -> dict:
    """Parse one PlaceObj('SatelliteSector', {...}) block using ClassDef defaults."""
    # ClassDef defaults for SatelliteSector:
    # Passability = "Land", TerrainType = "Savanna", Side = "enemy1",
    # Port = false, PortLocked = false, PricePerTile = false, Map = ""
    s: dict = {
        "Id": "",
        "source": source,
        "Map": "",
        "Passability": "Land",
        "TerrainType": "Savanna",
        "Side": "enemy1",
        "City": "none",
        "Label1": "",
        "Port": False,
        "PortLocked": False,
        "CanBeUsedForArrival": False,
        "PricePerTile": None,
        "Roads": set(),
        "BlockTravel": set(),
        "BlockTravelRiver": set(),
        "display_name": "",
    }
    for key in ("Id", "Map", "Passability", "TerrainType", "Side", "City", "Label1"):
        m = re.search(rf"'{key}',\s*\"((?:\\.|[^\"])*)\"", blk)
        if m:
            s[key] = m.group(1)
    for key in ("Port", "PortLocked", "CanBeUsedForArrival"):
        m = re.search(rf"'{key}',\s*(true|false)", blk)
        if m:
            s[key] = m.group(1) == "true"
    m_price = re.search(r"'PricePerTile',\s*(\d+)", blk)
    if m_price:
        s["PricePerTile"] = int(m_price.group(1))
    m_dn = re.search(
        r"'display_name',\s*T\(\s*\d+\s*,(?:\s*--\[\[.*?\]\])?\s*\"((?:\\.|[^\"])*)\"\s*\)",
        blk,
        re.S,
    )
    if m_dn:
        s["display_name"] = m_dn.group(1)
    for prop in ("Roads", "BlockTravel", "BlockTravelRiver"):
        s[prop] = parse_dir_prop(blk, prop)
    return s


def make_empty_sector(sid: str) -> dict:
    """Fallback generated by GenerateEmptySector when absent from CampaignPreset."""
    return {
        "Id": sid,
        "source": "generated_empty",
        "Map": "",
        "Passability": "Blocked",
        "TerrainType": "Highlands",
        "Side": "neutral",
        "City": "none",
        "Label1": "Blocked",
        "Port": False,
        "PortLocked": False,
        "CanBeUsedForArrival": False,
        "PricePerTile": None,
        "Roads": set(),
        "BlockTravel": set(),
        "BlockTravelRiver": set(),
        "display_name": "",
    }


def load_sectors(items_text: str) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], list[str], list[str]]:
    """Return (effective, campaign_preset, mod_items, duplicate_mod_items, mod_items_missing_sat_obj)."""
    cp_start = items_text.find("PlaceObj('ModItemCampaignPreset'")
    if cp_start == -1:
        raise RuntimeError("Could not find PlaceObj('ModItemCampaignPreset') in items.lua")
    cp_end = items_text.find("decorations =", cp_start)
    if cp_end == -1:
        cp_end = len(items_text)
    cp_text = items_text[cp_start:cp_end]

    campaign_sectors: dict[str, dict] = {}
    sat_starts = [m.start() for m in re.finditer(r"PlaceObj\('SatelliteSector',\s*\{", cp_text)]
    for i, st in enumerate(sat_starts):
        en = sat_starts[i + 1] if i + 1 < len(sat_starts) else len(cp_text)
        parsed = parse_satellite_sector(cp_text[st:en], "CampaignPreset")
        sid = parsed["Id"]
        if sid and "_Underground" not in sid and re.fullmatch(r"[A-P](?:[1-9]|[12][0-9]|3[0-2])", sid):
            campaign_sectors[sid] = parsed

    mod_sectors: dict[str, dict] = {}
    mod_duplicates: list[str] = []
    mod_missing_sat_obj: list[str] = []
    mod_starts = [m.start() for m in re.finditer(r"PlaceObj\('ModItemSector',\s*\{", items_text)]
    for st in mod_starts:
        en = items_text.find("PlaceObj('ModItem", st + 20)
        if en == -1:
            en = len(items_text)
        blk = items_text[st:en]
        m_camp = re.search(r"'campaignId',\s*\"([^\"]+)\"", blk)
        if m_camp and m_camp.group(1) != "HotDiamonds":
            continue
        m_sid = re.search(r"'sectorId',\s*\"([^\"]+)\"", blk)
        if not m_sid:
            continue
        sid = m_sid.group(1)
        if "_Underground" in sid or not re.fullmatch(r"[A-P](?:[1-9]|[12][0-9]|3[0-2])", sid):
            continue
        if sid in mod_sectors:
            mod_duplicates.append(sid)
        m_sat = re.search(r"PlaceObj\('SatelliteSector',\s*\{(.*)", blk, re.S)
        if not m_sat:
            mod_missing_sat_obj.append(sid)
            continue
        parsed = parse_satellite_sector(m_sat.group(1), "ModItemSector")
        if not parsed["Id"]:
            parsed["Id"] = sid
        mod_sectors[sid] = parsed

    effective: dict[str, dict] = {}
    for r in range(ROWS):
        for c in range(COLS):
            sid = f"{LETTERS[r]}{c + 1}"
            if sid in mod_sectors:
                effective[sid] = mod_sectors[sid]
            elif sid in campaign_sectors:
                effective[sid] = campaign_sectors[sid]
            else:
                effective[sid] = make_empty_sector(sid)

    return effective, campaign_sectors, mod_sectors, mod_duplicates, mod_missing_sat_obj


def can_step(
    sectors: dict[str, dict],
    from_id: str,
    to_id: str,
    direction: str,
    *,
    respect_port_locked: bool,
) -> bool:
    """Mirror JA3 SatelliteSquad.lua IsTravelBlocked / SectorTravelBlocked (land_water)."""
    a = sectors[from_id]
    b = sectors[to_id]
    if b["Passability"] == "Blocked":
        return False
    if direction in a["BlockTravel"]:
        return False
    if direction in a["BlockTravelRiver"]:
        return False
    if b["Passability"] == "Water" and a["Passability"] in ("Land", "Land and Water"):
        if not a["Port"]:
            return False
        if respect_port_locked and a["PortLocked"]:
            return False
    return True


def bfs_reachable(
    sectors: dict[str, dict],
    start_id: str,
    *,
    respect_port_locked: bool,
    reverse: bool = False,
) -> set[str]:
    visited = {start_id}
    q = deque([start_id])
    while q:
        cur = q.popleft()
        for d in DIRS:
            nxt = neighbor_id(cur, d)
            if not nxt or nxt in visited:
                continue
            ok = (
                can_step(sectors, nxt, cur, OPP[d], respect_port_locked=respect_port_locked)
                if reverse
                else can_step(sectors, cur, nxt, d, respect_port_locked=respect_port_locked)
            )
            if ok:
                visited.add(nxt)
                q.append(nxt)
    return visited


def check_ernie_and_shortcuts(
    mod_dir: Path,
    items_text: str,
    metadata_text: str,
    effective: dict[str, dict],
    campaign_sectors: dict[str, dict],
    mod_sectors: dict[str, dict],
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Vanilla shortcuts disabler script registration
    script_rel = "Code/System_JAZZ_DisableVanillaShortcuts.lua"
    script_path = mod_dir / script_rel
    if not script_path.is_file():
        errors.append(f"[shortcuts] Missing file: {script_rel}")
    if "'name', \"System_JAZZ_DisableVanillaShortcuts\"" not in items_text:
        errors.append("[shortcuts] ModItemCode 'System_JAZZ_DisableVanillaShortcuts' not registered in items.lua")
    if f'"{script_rel}"' not in metadata_text:
        errors.append(f"[shortcuts] '{script_rel}' not registered in metadata.lua")

    # 2. Ernie ports I5, L1, M6
    for pid in ERNIE_LOCKED_PORTS:
        s = effective[pid]
        if s["Passability"] != "Land and Water":
            errors.append(f"[ernie-port] {pid}: Passability is '{s['Passability']}', expected 'Land and Water'")
        if not s["Port"]:
            errors.append(f"[ernie-port] {pid}: Port must be true")
        if not s["PortLocked"]:
            errors.append(f"[ernie-port] {pid}: PortLocked must be true at campaign start")
        water_exits = [
            f"{d}->{neighbor_id(pid, d)}"
            for d in DIRS
            if (nid := neighbor_id(pid, d))
            and effective[nid]["Passability"] == "Water"
            and d not in s["BlockTravel"]
            and d not in s["BlockTravelRiver"]
            and OPP[d] not in effective[nid]["BlockTravel"]
        ]
        if not water_exits:
            errors.append(f"[ernie-port] {pid}: has no open two-way adjacent Water sector")

    # 3. Quest 02_LiberateErnie unlocks I5, L1, M6 via SectorSetPort
    q_id_pos = items_text.find('id = "02_LiberateErnie"')
    if q_id_pos == -1:
        errors.append("[ernie-quest] Could not find quest '02_LiberateErnie' in items.lua")
    else:
        q_start = items_text.rfind("PlaceObj('ModItemQuestsDef'", 0, q_id_pos)
        q_blk = items_text[q_start:q_id_pos] if q_start != -1 else ""
        unlocked = set(re.findall(r"PlaceObj\('SectorSetPort',\s*\{\s*sector_id\s*=\s*\"([A-P]\d+)\"", q_blk))
        for pid in ERNIE_LOCKED_PORTS:
            if pid not in unlocked:
                errors.append(f"[ernie-quest] 02_LiberateErnie missing SectorSetPort for {pid}")

    # 4. South Ernie coast N1..N6 <-> M1..M6
    for (sea_id, land_id), (exp_sea_blocked, exp_land_blocked) in ERNIE_SOUTH_COAST_EXPECTED.items():
        sea = effective[sea_id]
        land = effective[land_id]
        got_sea_blocked = "North" in sea["BlockTravel"]
        got_land_blocked = "South" in land["BlockTravel"]
        if got_sea_blocked != exp_sea_blocked:
            errors.append(
                f"[ernie-coast] {sea_id}->North ({land_id}) BlockTravel={got_sea_blocked}, expected {exp_sea_blocked}"
            )
        if got_land_blocked != exp_land_blocked:
            errors.append(
                f"[ernie-coast] {land_id}->South ({sea_id}) BlockTravel={got_land_blocked}, expected {exp_land_blocked}"
            )

    # 4b. North & East Ernie coast (only I5 open on north line; K7/L7 closed to sea)
    for (sea_id, sdir, land_id, ldir), (exp_s, exp_l) in ERNIE_NORTH_EAST_COAST_EXPECTED.items():
        got_s = sdir in effective[sea_id]["BlockTravel"]
        got_l = ldir in effective[land_id]["BlockTravel"]
        if got_s != exp_s:
            errors.append(f"[ernie-coast] {sea_id}->{sdir} ({land_id}) BlockTravel={got_s}, expected {exp_s}")
        if got_l != exp_l:
            errors.append(f"[ernie-coast] {land_id}->{ldir} ({sea_id}) BlockTravel={got_l}, expected {exp_l}")

    # 4c. K4 no legacy arrival; K7 no broken sea road; L6<->L7 two-way road & travel
    if effective["K4"]["CanBeUsedForArrival"]:
        errors.append("[ernie-k4] K4 still has legacy CanBeUsedForArrival=true")
    if "East" in effective["K7"]["Roads"]:
        errors.append("[ernie-k7] K7 still has broken Roads.East into K8 (Sea)")
    if "East" not in effective["L6"]["Roads"] or "West" not in effective["L7"]["Roads"]:
        errors.append("[ernie-l6-l7] L6<->L7 must have symmetric two-way Roads (L6.East & L7.West)")
    if "East" in effective["L6"]["BlockTravel"] or "West" in effective["L7"]["BlockTravel"]:
        errors.append("[ernie-l6-l7] L6<->L7 must not be blocked by BlockTravel")

    # 5. L1/L2/L3/L5 <-> M1/M2/M3/M5 barrier symmetry & no redundant BlockTravelRiver
    for col in (1, 2, 3, 5):
        lid, mid = f"L{col}", f"M{col}"
        if "South" not in effective[lid]["BlockTravel"]:
            errors.append(f"[ernie-ridge] {lid} missing BlockTravel.South")
        if "North" not in effective[mid]["BlockTravel"]:
            errors.append(f"[ernie-ridge] {mid} missing BlockTravel.North")
        if "South" in effective[lid]["BlockTravelRiver"]:
            errors.append(f"[ernie-ridge] {lid} still has redundant BlockTravelRiver.South")
    if "West" in effective["L1"]["BlockTravelRiver"]:
        errors.append("[ernie-ridge] L1 still has redundant BlockTravelRiver.West")

    # 6. Ernie containment with locked ports (start from M1)
    reach_locked = bfs_reachable(effective, "M1", respect_port_locked=True)
    leaked_water = sorted(sid for sid in reach_locked if effective[sid]["Passability"] == "Water")
    if leaked_water:
        errors.append(
            f"[ernie-containment] Squad can leak into Water from M1 while ports are locked: {leaked_water[:10]}"
        )
    ernie_playable_expected = {
        sid
        for sid in ERNIE_SCOPED_SECTORS
        if sid[0] in ("I", "J", "K", "L", "M") and effective[sid]["Passability"] in ("Land", "Land and Water")
    }
    missing_ernie = sorted(ernie_playable_expected - reach_locked)
    if missing_ernie:
        errors.append(f"[ernie-reachability] Unreachable Ernie sectors from M1 (ports locked): {missing_ernie}")

    # 7. ModItemSector <-> CampaignPreset sync on Ernie
    for sid in sorted(ERNIE_SCOPED_SECTORS):
        if sid in mod_sectors and sid in campaign_sectors:
            for field in CRITICAL_SYNC_FIELDS:
                if mod_sectors[sid][field] != campaign_sectors[sid][field]:
                    errors.append(
                        f"[ernie-sync] {sid}.{field} differs: ModItemSector={mod_sectors[sid][field]!r} "
                        f"vs CampaignPreset={campaign_sectors[sid][field]!r}"
                    )

    return errors, warnings


def check_global_graph(
    effective: dict[str, dict],
    campaign_sectors: dict[str, dict],
    mod_sectors: dict[str, dict],
    mod_duplicates: list[str],
    mod_missing_sat_obj: list[str] | None = None,
    mod_dir: Path | None = None,
) -> dict[str, list[str]]:
    issues: dict[str, list[str]] = {
        "duplicate_mod_item_sector": [],
        "mod_item_missing_satellite_obj": sorted(set(mod_missing_sat_obj or [])),
        "mod_item_missing_map_folder": [],
        "mod_vs_campaign_drift": [],
        "invalid_port_passability": [],
        "inland_dead_port": [],
        "playable_without_map": [],
        "asymmetric_block_travel": [],
        "asymmetric_block_travel_river": [],
        "asymmetric_roads": [],
        "invalid_road_target": [],
        "redundant_block_travel_river": [],
        "unreachable_with_unlocked_ports": [],
        "one_way_trap_sectors": [],
    }

    for sid in sorted(set(mod_duplicates)):
        issues["duplicate_mod_item_sector"].append(sid)

    if mod_dir is not None:
        maps_root = mod_dir / "Maps"
        for sid, ms in sorted(mod_sectors.items(), key=lambda kv: sector_coords(kv[0])):
            mid = ms.get("Map") or ""
            if mid and not (maps_root / mid / "mapdata.lua").is_file():
                issues["mod_item_missing_map_folder"].append(f"{sid} ({mid})")

    for sid in sorted(set(mod_sectors) & set(campaign_sectors)):
        for field in CRITICAL_SYNC_FIELDS:
            if mod_sectors[sid][field] != campaign_sectors[sid][field]:
                issues["mod_vs_campaign_drift"].append(
                    f"{sid}.{field}: ModItem={mod_sectors[sid][field]!r} vs Campaign={campaign_sectors[sid][field]!r}"
                )

    for sid in sorted(effective, key=sector_coords):
        s = effective[sid]
        p = s["Passability"]

        if p in ("Land", "Land and Water") and not s["Map"]:
            issues["playable_without_map"].append(sid)

        if s["Port"]:
            if p != "Land and Water":
                issues["invalid_port_passability"].append(f"{sid} (Passability={p})")
            has_open_water = any(
                (nid := neighbor_id(sid, d))
                and effective[nid]["Passability"] == "Water"
                and d not in s["BlockTravel"]
                and d not in s["BlockTravelRiver"]
                and OPP[d] not in effective[nid]["BlockTravel"]
                for d in DIRS
            )
            if not has_open_water:
                issues["inland_dead_port"].append(sid)

        for d in DIRS:
            nid = neighbor_id(sid, d)
            if d in s["BlockTravel"] and d in s["BlockTravelRiver"]:
                issues["redundant_block_travel_river"].append(f"{sid}.{d}")

            if d in s["Roads"]:
                if not nid:
                    issues["invalid_road_target"].append(f"{sid}.{d}->OFFMAP")
                elif effective[nid]["Passability"] in ("Water", "Blocked"):
                    issues["invalid_road_target"].append(
                        f"{sid}.{d}->{nid} ({effective[nid]['Passability']})"
                    )
                elif d in s["BlockTravel"]:
                    issues["invalid_road_target"].append(f"{sid}.{d}->{nid} (blocked by BlockTravel)")

            if not nid:
                continue

            nb = effective[nid]
            opp = OPP[d]

            # Report each undirected pair once (East and South only)
            if d in ("East", "South"):
                ab_bt = d in s["BlockTravel"]
                ba_bt = opp in nb["BlockTravel"]
                if ab_bt != ba_bt:
                    one_way_key = (sid, d) if ab_bt else (nid, opp)
                    if one_way_key not in ALLOWED_ONE_WAY_BLOCK_TRAVEL:
                        issues["asymmetric_block_travel"].append(
                            f"{sid}.{d}={ab_bt} vs {nid}.{opp}={ba_bt}"
                        )

                ab_btr = d in s["BlockTravelRiver"]
                ba_btr = opp in nb["BlockTravelRiver"]
                if ab_btr != ba_btr:
                    issues["asymmetric_block_travel_river"].append(
                        f"{sid}.{d}={ab_btr} vs {nid}.{opp}={ba_btr}"
                    )

                ab_rd = d in s["Roads"]
                ba_rd = opp in nb["Roads"]
                if ab_rd != ba_rd:
                    issues["asymmetric_roads"].append(
                        f"{sid}.{d}={ab_rd} vs {nid}.{opp}={ba_rd}"
                    )

    reach_unlocked = bfs_reachable(effective, "M1", respect_port_locked=False)
    return_unlocked = bfs_reachable(effective, "M1", respect_port_locked=False, reverse=True)
    for sid in sorted(effective, key=sector_coords):
        if effective[sid]["Passability"] not in ("Land", "Land and Water"):
            continue
        if sid not in reach_unlocked and sid not in INTENTIONALLY_SEALED_WIP_SECTORS:
            issues["unreachable_with_unlocked_ports"].append(sid)
        if sid in reach_unlocked and sid not in return_unlocked:
            issues["one_way_trap_sectors"].append(sid)

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate JAZZ Maps satellite sector graph and ports.")
    default_mod_dir = Path(__file__).resolve().parents[2]
    parser.add_argument("--mod-dir", type=Path, default=default_mod_dir, help="Path to JAZZ Maps mod root")
    parser.add_argument(
        "--scope",
        choices=("ernie", "all"),
        default="all",
        help="'ernie' fails only on Stage-1 Ernie/shortcuts checks; 'all' fails on any global graph error",
    )
    parser.add_argument("--json", type=Path, default=None, help="Optional path to write JSON report")
    parser.add_argument("--limit", type=int, default=20, help="Max items printed per global issue category")
    args = parser.parse_args()

    mod_dir = args.mod_dir.resolve()
    items_path = mod_dir / "items.lua"
    metadata_path = mod_dir / "metadata.lua"
    if not items_path.is_file():
        print(f"ERROR: items.lua not found at {items_path}", file=sys.stderr)
        return 2

    items_text = items_path.read_text(encoding="utf-8", errors="replace")
    metadata_text = metadata_path.read_text(encoding="utf-8", errors="replace") if metadata_path.is_file() else ""

    effective, campaign_sectors, mod_sectors, mod_duplicates, mod_missing_sat_obj = load_sectors(items_text)
    ernie_errors, ernie_warnings = check_ernie_and_shortcuts(
        mod_dir, items_text, metadata_text, effective, campaign_sectors, mod_sectors
    )
    global_issues = check_global_graph(effective, campaign_sectors, mod_sectors, mod_duplicates, mod_missing_sat_obj, mod_dir=mod_dir)

    counts = {k: len(v) for k, v in global_issues.items()}
    total_global = sum(counts.values())

    print("=== JAZZ Maps Sector Graph Validator ===")
    print(f"Mod dir: {mod_dir}")
    print(
        f"Sectors: 512 total | CampaignPreset={len(campaign_sectors)} | "
        f"ModItemSector={len(mod_sectors)} | Playable="
        f"{sum(1 for s in effective.values() if s['Passability'] in ('Land', 'Land and Water'))}"
    )

    print(f"\n[Ernie & Vanilla Shortcuts] errors={len(ernie_errors)} warnings={len(ernie_warnings)}")
    for err in ernie_errors:
        print(f"  ERROR: {err}")
    for warn in ernie_warnings:
        print(f"  WARN:  {warn}")
    if not ernie_errors:
        print("  OK: Ernie ports (I5/L1/M6), south coast, ridge barriers, containment, and shortcut disabler verified.")

    print(f"\n[Global 512-Sector Audit] total_issues={total_global}")
    for cat, vals in global_issues.items():
        status = "OK" if not vals else f"{len(vals)} issue(s)"
        print(f"  - {cat}: {status}")
        if vals and args.limit > 0:
            shown = vals[: args.limit]
            print(f"      {', '.join(shown)}" + (f" ... (+{len(vals) - len(shown)} more)" if len(vals) > len(shown) else ""))

    if args.json:
        report = {
            "ernie_errors": ernie_errors,
            "ernie_warnings": ernie_warnings,
            "global_counts": counts,
            "global_issues": global_issues,
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nJSON report written to {args.json}")

    if ernie_errors:
        print("\nRESULT: FAIL (Ernie/shortcuts checks failed)")
        return 1
    if args.scope == "all" and total_global > 0:
        print("\nRESULT: FAIL (Global graph checks have open issues; pass --scope ernie for Stage 1 gate)")
        return 1

    print(f"\nRESULT: OK (scope={args.scope})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
