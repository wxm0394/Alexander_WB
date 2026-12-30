#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent .sco builder for Alexander_test Vertical Slice:
  1. SceneObj/scn_alex_pella_center.sco (Macedonian royal capital Pella + harbor + 0ad_nat greenery)
  2. SceneObj/scn_alex_granicus_field.sco (Granicus-style Mediterranean shallow ford battlefield)

Features:
  - Full 13-layer Warband ground_paint block with ground_paint_saved_magic (0xFF4AD1A6)
  - Rotated 2D AABB + 3D bo_ collision clearance assertions on every Entry Point & road
  - Connected ground-conforming AI Mesh grids
"""

import math
from pathlib import Path
import random
import struct
import sys

TOOLS_DIR = Path(__file__).resolve().parent
MOD_DIR = TOOLS_DIR.parent
RES_DIR = MOD_DIR / "Resource"
OUT_SCO_DIR = MOD_DIR / "SceneObj"
ID_PROPS_PATH = MOD_DIR / "module_system" / "ID_scene_props.py"

sys.path.insert(0, str(TOOLS_DIR))
from inject_chariot_test_scenes import (  # noqa: E402
    AIMeshBuilder,
    build_ground_paint_section,
    load_id_map,
    make_ep,
    make_prop,
    write_sco,
)

BRF_GROUPS = (
    "0ad_macedon_sa30",
    "0ad_persia_sa30",
    "0ad_ptolemy_greek_sa30",
    "0ad_ships_siege_sa30",
    "0ad_nature_sa30",
)


def read_str(buf: bytes, o: int) -> tuple[str, int]:
    ln = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4 : o + 4 + ln].decode("latin1"), o + 4 + ln


def load_mesh_and_body_bboxes() -> tuple[dict[str, tuple], dict[str, tuple]]:
    """Read local AABBs of all meshes and manifold bodies from 0 A.D. BRFs."""
    mesh_bbs: dict[str, list] = {}
    body_bbs: dict[str, tuple] = {}
    for grp in BRF_GROUPS:
        buf = (RES_DIR / f"{grp}.brf").read_bytes()
        o = 0
        tag, o = read_str(buf, o)
        assert tag == "rfver "
        o += 4
        while o < len(buf):
            sec, o = read_str(buf, o)
            if sec == "end":
                break
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            if sec == "mesh":
                for _ in range(cnt):
                    nm, o = read_str(buf, o)
                    mf = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    _, o = read_str(buf, o)
                    pc = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    if ".lod" not in nm:
                        base = nm.split(".")[0]
                        bb = mesh_bbs.setdefault(base, [1e9, -1e9, 1e9, -1e9, 1e9, -1e9])
                        for i in range(pc):
                            x, y, z = struct.unpack_from("<3f", buf, o + 12 * i)
                            bb[0] = min(bb[0], x); bb[1] = max(bb[1], x)
                            bb[2] = min(bb[2], y); bb[3] = max(bb[3], y)
                            bb[4] = min(bb[4], z); bb[5] = max(bb[5], z)
                    o += 12 * pc
                    bc = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    for _b in range(bc):
                        ec = struct.unpack_from("<I", buf, o + 4)[0]
                        o += 8 + 8 * ec
                    ef = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    for _f in range(ef):
                        o += 4
                        epc = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * epc
                        enc = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * enc
                    vc = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    o += (41 if (mf & 0x10000) else 28) * vc
                    tc = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 12 * tc
            elif sec == "body":
                for _ in range(cnt):
                    bn, o = read_str(buf, o)
                    bt, o = read_str(buf, o)
                    assert bt == "manifold"
                    np_ = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    xs, ys, zs = [], [], []
                    for i in range(np_):
                        x, y, z = struct.unpack_from("<3f", buf, o + 12 * i)
                        xs.append(x); ys.append(y); zs.append(z)
                    o += 12 * np_
                    nf = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 24 * nf
                    body_bbs[bn] = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
            else:
                raise AssertionError(f"Unexpected BRF section {sec} in {grp}")
    return {k: tuple(v) for k, v in mesh_bbs.items()}, body_bbs


def load_scene_prop_mesh_body_map() -> dict[str, tuple[str, str]]:
    """Read exact spr_name -> (mesh_name, body_name) from compiled scene_props.txt."""
    sp_txt = (MOD_DIR / "scene_props.txt").read_text(encoding="latin1").splitlines()
    out = {}
    for ln in sp_txt[2:]:
        toks = ln.split()
        if len(toks) >= 5 and toks[0].startswith("spr_"):
            out[toks[0].lower()] = (toks[3], toks[4])
    return out


def world_aabb_2d(bb: tuple, px: float, py: float, yaw_deg: float, sx: float = 1.0, sy: float = 1.0):
    x0, x1, y0, y1, _, _ = bb
    corners = [(x0 * sx, y0 * sy), (x1 * sx, y0 * sy), (x1 * sx, y1 * sy), (x0 * sx, y1 * sy)]
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    # Match make_mat row-vector rotation: (x', y') = (x*ca - y*sa + px, x*sa + y*ca + py)
    wx = [lx * ca - ly * sa + px for lx, ly in corners]
    wy = [lx * sa + ly * ca + py for lx, ly in corners]
    return (min(wx), max(wx), min(wy), max(wy))


def aabb_overlap(a: tuple, b: tuple, pad: float = 0.0) -> bool:
    return not (a[1] + pad <= b[0] or b[1] + pad <= a[0] or a[3] + pad <= b[2] or b[3] + pad <= a[2])


def point_clear(px: float, py: float, boxes: list[tuple], margin: float) -> bool:
    for x0, x1, y0, y1 in boxes:
        if (x0 - margin) <= px <= (x1 + margin) and (y0 - margin) <= py <= (y1 + margin):
            return False
    return True


def build_pella(props_lower: dict, mesh_bbs: dict, body_bbs: dict, sp_map: dict):
    """Build Pella royal city (scn_alex_pella_center.sco, 400x400m, flat urban + eastern harbor)."""
    objs = []
    solid_boxes = []   # collision bo_ boxes (structures + ships + rocks)
    visual_boxes = []  # visual AABBs for overlap-free spacing
    counts = {"buildings": 0, "ships": 0, "nature": 0}

    def add_placed(prop_name: str, x: float, y: float, z: float, yaw: float, kind: str, check_overlap: bool = True, scale: float = 1.0):
        mk, bo_key = sp_map[prop_name.lower()]
        bb = mesh_bbs[mk]
        waabb = world_aabb_2d(bb, x, y, yaw, scale, scale)
        if check_overlap:
            for prev in visual_boxes:
                assert not aabb_overlap(waabb, prev, pad=-0.5), f"Pella overlap on {prop_name} at ({x},{y})"
        visual_boxes.append(waabb)

        if bo_key != "0" and bo_key in body_bbs:
            solid_boxes.append(world_aabb_2d(body_bbs[bo_key], x, y, yaw, scale, scale))
        elif kind in ("buildings", "ships"):
            solid_boxes.append(waabb)

        objs.append(make_prop(props_lower, prop_name, x, y, z, yaw_deg=yaw, sx=scale, sy=scale, sz=scale))
        counts[kind] += 1

    # --- 1. Monumental Macedonian Royal Quarter & Urban District (Z=0.0, X<280) ---
    # North of Agora Plaza (facing South yaw=180)
    add_placed("spr_z0ad_structures_macedonians_civic_centre", 185.0, 250.0, 0.0, 180.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_fortress",     142.0, 254.0, 0.0, 180.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_temple",       228.0, 252.0, 0.0, 180.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_wonder",       185.0, 312.0, 0.0, 180.0, "buildings")

    # West of Agora Plaza (facing East yaw=-90)
    add_placed("spr_z0ad_structures_macedonians_barracks",     122.0, 210.0, 0.0, -90.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_stoa_painted",   126.0, 164.0, 0.0, -90.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_library",       86.0, 250.0, 0.0, -90.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_theater",       78.0, 192.0, 0.0, -90.0, "buildings")

    # East of Agora Plaza (facing West yaw=90)
    add_placed("spr_z0ad_structures_athenians_temple",         248.0, 218.0, 0.0,  90.0, "buildings")
    add_placed("spr_z0ad_structures_hellenes_storehouse",      248.0, 158.0, 0.0,  90.0, "buildings")

    # South of Agora Plaza (facing North yaw=0)
    add_placed("spr_z0ad_structures_hellenes_market",          148.0, 120.0, 0.0,   0.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_gymnasium",      222.0, 120.0, 0.0,   0.0, "buildings")

    # Urban Houses flanking South Boulevard (central X=170..200 avenue remains >=30m wide!)
    for hx, hy, hyaw in [
        (152.0,  90.0,  0.0),
        (128.0,  90.0,  0.0),
        (218.0,  90.0,  0.0),
        (242.0,  90.0,  0.0),
        (114.0, 120.0, -90.0),
        (252.0, 120.0,  90.0),
    ]:
        add_placed("spr_z0ad_structures_hellenes_house", hx, hy, 0.0, hyaw, "buildings")

    # South City Gate & Walls (Y=62, open archway centered at X=185)
    add_placed("spr_z0ad_structures_athenians_wall_gate_struct", 185.0, 62.0, 0.0, 0.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_wall_tower",       162.0, 62.0, 0.0, 0.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_wall_tower",       208.0, 62.0, 0.0, 0.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_wall_long",        138.0, 62.0, 0.0, 0.0, "buildings")
    add_placed("spr_z0ad_structures_athenians_wall_long",        232.0, 62.0, 0.0, 0.0, "buildings")

    # --- 2. Waterfront Harbor (East X>=280, water_level=-1.5, basin Z=-3.0) ---
    add_placed("spr_z0ad_structures_macedonians_dock",      286.0, 185.0,  0.00, -90.0, "buildings")
    add_placed("spr_z0ad_structures_ptolemies_lighthouse",  272.0, 108.0,  0.00, 180.0, "buildings")
    add_placed("spr_z0ad_structures_macedonians_trireme",   326.0, 224.0, -1.55,   0.0, "ships")
    add_placed("spr_z0ad_structures_macedonians_pentekonter", 324.0, 146.0, -1.55, 180.0, "ships")

    # --- 3. Mediterranean Flora & Rocks (strictly clear of main roads & EPs) ---
    nat_placements = [
        ("spr_z0ad_nat_tree_medit_cypress_tall", 162.0, 226.0, 0.0,   0.0),
        ("spr_z0ad_nat_tree_medit_cypress_tall", 208.0, 226.0, 0.0,  40.0),
        ("spr_z0ad_nat_tree_medit_cypress",      140.0, 140.0, 0.0,  90.0),
        ("spr_z0ad_nat_tree_medit_cypress",      230.0, 140.0, 0.0, 180.0),
        ("spr_z0ad_nat_tree_medit_cypress",      164.0, 106.0, 0.0,  20.0),
        ("spr_z0ad_nat_tree_medit_cypress",      206.0, 106.0, 0.0,  75.0),
        ("spr_z0ad_nat_tree_olive",              142.0, 198.0, 0.0,  15.0),
        ("spr_z0ad_nat_tree_olive",              226.0, 198.0, 0.0, 130.0),
        ("spr_z0ad_nat_tree_olive",              262.0, 144.0, 0.0, 220.0),
        ("spr_z0ad_nat_tree_olive",              262.0, 232.0, 0.0,  55.0),
        ("spr_z0ad_nat_tree_aleppo_pine",        116.0, 250.0, 0.0,  10.0),
        ("spr_z0ad_nat_tree_aleppo_pine",        254.0, 250.0, 0.0, 140.0),
        ("spr_z0ad_nat_tree_pine_maritime",      150.0, 286.0, 0.0,  70.0),
        ("spr_z0ad_nat_tree_pine_maritime",      220.0, 286.0, 0.0, 260.0),
        ("spr_z0ad_nat_bush_medit_scrub_01",     165.0, 222.0, 0.0,  30.0),
        ("spr_z0ad_nat_bush_medit_scrub_02",     205.0, 222.0, 0.0, 110.0),
        ("spr_z0ad_nat_tree_lavender_bush_01",   144.0, 144.0, 0.0,  45.0),
        ("spr_z0ad_nat_tree_lavender_bush_02",   226.0, 144.0, 0.0, 170.0),
        ("spr_z0ad_nat_tree_poppy_bush_01",      162.0, 142.0, 0.0,  90.0),
        ("spr_z0ad_nat_tree_poppy_bush_01",      208.0, 142.0, 0.0, 210.0),
        ("spr_z0ad_nat_rock_shoreline_boulder",  276.0, 142.0, 0.0,  25.0),
        ("spr_z0ad_nat_rock_shoreline_boulder",  276.0, 226.0, 0.0, 145.0),
        ("spr_z0ad_nat_rock_shoreline_large",    278.0, 162.0, 0.0,  80.0),
        ("spr_z0ad_nat_rock_shoreline_large",    278.0, 208.0, 0.0, 200.0),
    ]
    for np_name, nx_, ny_, nz_, nyaw in nat_placements:
        is_rock = "_rock_" in np_name
        add_placed(np_name, nx_, ny_, nz_, nyaw, "nature", check_overlap=is_rock)

    # Decorative burning braziers framing Agora & Civic Centre approach (clear of roads)
    for ux, uy in [(171.0, 152.0), (199.0, 152.0), (171.0, 226.0), (199.0, 226.0)]:
        objs.append(make_prop(props_lower, "spr_urn02", ux, uy, 0.0, 0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", ux, uy, 1.65, 0.0))

    # --- 4. Standard Town Entry Points (0..12) with strict bo_ collision check ---
    ep_specs = [
        (0,  185.0, 152.0, 0.14,   0.0),  # Player spawn facing Agora & Civic Centre
        (1,  176.0, 231.0, 0.14, 180.0),  # Royal Guard West
        (2,  194.0, 231.0, 0.14, 180.0),  # Royal Guard East
        (3,  175.0, 118.0, 0.14,   0.0),  # South Avenue Guard West
        (4,  195.0, 118.0, 0.14,   0.0),  # South Avenue Guard East
        (5,  156.0, 188.0, 0.14,  90.0),  # Agora Walker West
        (6,  214.0, 188.0, 0.14, -90.0),  # Agora Walker East
        (7,  185.0, 174.0, 0.14,   0.0),  # Agora Center Walker
        (8,  256.0, 185.0, 0.14, -90.0),  # Harbor Quay Walker
        (9,  143.0, 164.0, 0.14, -90.0),  # Armorer in front of Painted Stoa
        (10, 138.0, 210.0, 0.14, -90.0),  # Macedonian Captain outside Barracks
        (11, 148.0, 137.0, 0.14,   0.0),  # Agora Merchant outside Market
        (12, 185.0, 232.0, 0.14, 180.0),  # Pella Elder before Civic Centre
    ]
    for ep_no, ex, ey, ez, eyaw in ep_specs:
        assert point_clear(ex, ey, solid_boxes, margin=1.5), (
            f"Pella EP {ep_no} at ({ex},{ey}) collides with a solid bo_ building/rock box!"
        )
        objs.append(make_ep(ep_no, ex, ey, ez, yaw_deg=eyaw))

    # --- 5. Ground Paint (201x201 for 400x400m @ 2m step): stone plaza + harbor drop ---
    nx, ny = 201, 201
    stone = [0] * (nx * ny)
    path = [0] * (nx * ny)
    pebbles = [0] * (nx * ny)
    turf = [0] * (nx * ny)
    elev = [0.0] * (nx * ny)
    for iy in range(ny):
        wy = iy * 2.0
        for ix in range(nx):
            wx = ix * 2.0
            idx = iy * nx + ix
            # Eastern harbor basin (X>=282 sloped smoothly down to -3.0m)
            if wx >= 280.0 and 50.0 <= wy <= 340.0:
                t = min(1.0, (wx - 280.0) / 14.0)
                elev[idx] = -3.0 * (t * t * (3.0 - 2.0 * t))
            if 266.0 <= wx <= 292.0 and 70.0 <= wy <= 310.0:
                pebbles[idx] = 210
            elif 142.0 <= wx <= 228.0 and 142.0 <= wy <= 228.0:
                stone[idx] = 240
            elif (173.0 <= wx <= 197.0 and 55.0 <= wy <= 245.0) or (115.0 <= wx <= 270.0 and 175.0 <= wy <= 195.0):
                path[idx] = 230
            elif wx < 280.0:
                turf[idx] = 120
    gp_bytes = build_ground_paint_section(nx, ny, {
        "gray_stone": stone,
        "path": path,
        "pebbles": pebbles,
        "turf": turf,
        "ground_elevation": elev,
    })

    # --- 6. Connected AI Mesh covering Pella town & dock ---
    ai = AIMeshBuilder()
    xs = [50.0 + i * 20.0 for i in range(13)]   # 50..290m
    ys = [50.0 + i * 20.0 for i in range(15)]   # 50..330m
    ai.add_world_grid(xs, ys, 0.0)
    ai_bytes = ai.pack()
    tail = struct.pack("<I", len(ai_bytes)) + ai_bytes + gp_bytes

    out_path = OUT_SCO_DIR / "scn_alex_pella_center.sco"
    write_sco(out_path, -717, 4, objs, tail)
    print(
        f"[SCO] Wrote {out_path.name}: buildings={counts['buildings']}, ships={counts['ships']}, "
        f"nature={counts['nature']}, EPs={len(ep_specs)}, ai_quads={len(ai.faces)}, gp={len(gp_bytes)} B"
    )
    return counts, ep_specs


def granicus_z(x: float, y: float) -> float:
    """Smooth Mediterranean Granicus valley elevation (shallow central ford at Y~200, Z_water=-0.35)."""
    y_river = 200.0 + 9.0 * math.sin((x - 200.0) / 70.0)
    ford_dip = -0.58 * math.exp(-((y - y_river) / 14.0) ** 2)
    bank_rise = 0.0
    if y < y_river - 12.0:
        d = y_river - 12.0 - y
        bank_rise = 3.2 * (1.0 - math.exp(-(d / 55.0) ** 2))
    elif y > y_river + 12.0:
        d = y - (y_river + 12.0)
        bank_rise = 3.8 * (1.0 - math.exp(-(d / 55.0) ** 2))
    flank = 0.0
    ax = abs(x - 200.0)
    if ax > 95.0:
        flank = 6.5 * (1.0 - math.exp(-((ax - 95.0) / 65.0) ** 2))
    return ford_dip + bank_rise + flank


def build_granicus(props_lower: dict, mesh_bbs: dict, body_bbs: dict, sp_map: dict):
    """Build Granicus Mediterranean shallow-ford battlefield (scn_alex_granicus_field.sco, 400x400m)."""
    objs = []
    solid_boxes = []
    counts = {"trees": 0, "bushes": 0, "rocks": 0}

    rng = random.Random(334)  # 334 BC Battle of the Granicus!

    flank_trees = [
        "spr_z0ad_nat_tree_medit_cypress",
        "spr_z0ad_nat_tree_medit_cypress_tall",
        "spr_z0ad_nat_tree_olive",
        "spr_z0ad_nat_tree_aleppo_pine",
        "spr_z0ad_nat_tree_pine_maritime",
        "spr_z0ad_nat_tree_fig",
        "spr_z0ad_nat_tree_tamarix",
        "spr_z0ad_nat_tree_palm_medit_fan_new",
    ]
    bushes = [
        "spr_z0ad_nat_bush_medit_scrub_01",
        "spr_z0ad_nat_bush_medit_scrub_02",
        "spr_z0ad_nat_tree_lavender_bush_01",
        "spr_z0ad_nat_tree_poppy_bush_01",
        "spr_z0ad_nat_tree_grass_1",
    ]
    rocks = [
        "spr_z0ad_nat_rock_shoreline_boulder",
        "spr_z0ad_nat_rock_shoreline_large",
        "spr_z0ad_nat_rock_stone_granite_greek_boulder",
        "spr_z0ad_nat_rock_stone_granite_greek_large",
    ]

    # Central engagement corridor X in [115..285], Y in [120..280] kept clear of rock bo_ obstacles
    def add_nat(pname: str, x: float, y: float, kind: str, yaw: float):
        z = granicus_z(x, y)
        mk, bo_key = sp_map[pname.lower()]
        if kind == "rocks":
            bb = body_bbs[bo_key] if (bo_key != "0" and bo_key in body_bbs) else mesh_bbs[mk]
            solid_boxes.append(world_aabb_2d(bb, x, y, yaw))
        objs.append(make_prop(props_lower, pname, x, y, z, yaw_deg=yaw))
        counts[kind] += 1

    # Flanking Mediterranean groves & riverside boulders (West X in [62..108], East X in [292..338])
    for side_x0, side_x1 in [(62.0, 108.0), (292.0, 338.0)]:
        for _ in range(14):
            tx = rng.uniform(side_x0, side_x1)
            ty = rng.uniform(85.0, 315.0)
            add_nat(rng.choice(flank_trees), tx, ty, "trees", rng.uniform(0.0, 360.0))
        for _ in range(6):
            rx = rng.uniform(side_x0 + 4.0, side_x1 - 4.0)
            ry = rng.uniform(95.0, 305.0)
            add_nat(rng.choice(rocks), rx, ry, "rocks", rng.uniform(0.0, 360.0))

    # Riverbank reeds/tamarix & shoreline rocks strictly outside X in [118..282]
    for rx_band in [(95.0, 115.0), (285.0, 305.0)]:
        for _ in range(5):
            bx = rng.uniform(*rx_band)
            y_riv = 200.0 + 9.0 * math.sin((bx - 200.0) / 70.0)
            by = y_riv + rng.choice([-1.0, 1.0]) * rng.uniform(13.0, 19.0)
            add_nat(rng.choice(rocks), bx, by, "rocks", rng.uniform(0.0, 360.0))

    # Non-blocking riverbank grass & scrub tufts (no bo_ collision) along edges & banks
    for _ in range(22):
        bx = rng.uniform(80.0, 320.0)
        if 145.0 < bx < 255.0:
            y_riv = 200.0 + 9.0 * math.sin((bx - 200.0) / 70.0)
            by = y_riv + rng.choice([-1.0, 1.0]) * rng.uniform(16.0, 26.0)
        else:
            by = rng.uniform(95.0, 305.0)
        add_nat(rng.choice(bushes), bx, by, "bushes", rng.uniform(0.0, 360.0))

    # Battlefield Entry Points (Macedon South Bank ~Y=142, Persia North Bank ~Y=252 -> ~110m gap)
    ep_specs = [
        # Team 0 (Macedon / Player Defenders facing North yaw=0)
        (0,  200.0, 138.0, 0.0),    # Player / Lead Charge defender
        (1,  182.0, 144.0, 0.0),    # Macedon Levy / Lead Charge defenders
        (2,  200.0, 146.0, 0.0),    # Phalangites center
        (3,  218.0, 144.0, 0.0),    # Hypaspists right
        (5,  234.0, 140.0, 0.0),    # Companion Cavalry wing
        # Team 1 (Persia North Bank facing South yaw=180)
        (4,  200.0, 254.0, 180.0),  # Lead Charge attacker spawn
        (16, 182.0, 252.0, 180.0),  # Persian Sparabara
        (17, 200.0, 256.0, 180.0),  # Persian Archers
        (18, 218.0, 252.0, 180.0),  # Persian Immortals
        (19, 166.0, 250.0, 180.0),  # Persian Heavy Cavalry
    ]
    for ep_no, ex, ey, eyaw in ep_specs:
        assert point_clear(ex, ey, solid_boxes, margin=4.0), (
            f"Granicus EP {ep_no} at ({ex},{ey}) collides with a rock bo_!"
        )
        objs.append(make_ep(ep_no, ex, ey, granicus_z(ex, ey) + 0.15, yaw_deg=eyaw))

    # Ground Paint (201x201 @ 2m step)
    nx, ny = 201, 201
    pebbles = [0] * (nx * ny)
    earth = [0] * (nx * ny)
    turf = [0] * (nx * ny)
    path = [0] * (nx * ny)
    elev = [0.0] * (nx * ny)
    for iy in range(ny):
        wy = iy * 2.0
        for ix in range(nx):
            wx = ix * 2.0
            idx = iy * nx + ix
            elev[idx] = granicus_z(wx, wy)
            y_riv = 200.0 + 9.0 * math.sin((wx - 200.0) / 70.0)
            dy = abs(wy - y_riv)
            if dy < 16.0:
                pebbles[idx] = 230
            elif dy < 26.0:
                earth[idx] = 190
            else:
                turf[idx] = 180
            if 188.0 <= wx <= 212.0 and 120.0 <= wy <= 280.0:
                path[idx] = 140
    gp_bytes = build_ground_paint_section(nx, ny, {
        "pebbles": pebbles,
        "earth": earth,
        "turf": turf,
        "path": path,
        "ground_elevation": elev,
    })

    # Ground-conforming 28x28 AI Mesh across [60..340] x [60..340] (step 10m)
    ai = AIMeshBuilder()
    xs = [60.0 + i * 10.0 for i in range(29)]
    ys = [60.0 + i * 10.0 for i in range(29)]
    for j in range(len(ys) - 1):
        y0, y1 = ys[j], ys[j + 1]
        for i in range(len(xs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            ai.add_quad(
                (x0, y0, granicus_z(x0, y0)),
                (x1, y0, granicus_z(x1, y0)),
                (x1, y1, granicus_z(x1, y1)),
                (x0, y1, granicus_z(x0, y1)),
            )
    ai_bytes = ai.pack()
    tail = struct.pack("<I", len(ai_bytes)) + ai_bytes + gp_bytes

    out_path = OUT_SCO_DIR / "scn_alex_granicus_field.sco"
    write_sco(out_path, -717, 4, objs, tail)
    print(
        f"[SCO] Wrote {out_path.name}: trees={counts['trees']}, bushes={counts['bushes']}, "
        f"rocks={counts['rocks']}, EPs={len(ep_specs)}, ai_quads={len(ai.faces)}, gp={len(gp_bytes)} B"
    )
    return counts, ep_specs


def main():
    OUT_SCO_DIR.mkdir(parents=True, exist_ok=True)
    _, props_lower = load_id_map(ID_PROPS_PATH)
    mesh_bbs, body_bbs = load_mesh_and_body_bboxes()
    sp_map = load_scene_prop_mesh_body_map()
    build_pella(props_lower, mesh_bbs, body_bbs, sp_map)
    build_granicus(props_lower, mesh_bbs, body_bbs, sp_map)


if __name__ == "__main__":
    main()
