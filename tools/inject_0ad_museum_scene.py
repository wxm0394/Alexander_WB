#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent .sco builder for the 0 A.D. Four-Zone Open-Air Architecture, Foliage & Naval Museum
(`SceneObj/scn_0ad_open_air_museum.sco` in `Alexander_test`).

Arranges all 175 `spr_z0ad_*` scene props using exact 3D bounding boxes measured directly
from `Resource/0ad_*_sa30.brf`:
  - Zone 1 (NW Quadrant, EP 1): Macedon Royal Quarter (10 props; Wonder cypress & Civic ivy front row)
  - Zone 2 (NE Quadrant, EP 2): Persian Empire & Hanging Gardens (36 props; Hanging Gardens 15 DXT5
                                foliage cutouts + translucent waterfall, Apadana & Lamassu front row)
  - Zone 3 (SW+SC Quadrant, EP 3 & EP 6): Ptolemaic Egypt (front row: Temple giant-cane & cutout murals)
                                + Athens, Sparta & Hellenic City-States (111 props total)
  - Zone 4 (SE Drydock Quadrant, EP 4): Naval Warships & Siege Arsenal (18 props; ships raised on drydock
                                blocks to display full bronze rams, oars & double-sided rigging shrouds)

Hard mathematical assertions:
  - Exact 175/175 unique `spr_z0ad_*` coverage (zero missing, zero duplicates)
  - Pairwise 2D AABB clearance > 0 across all 175 exhibition props (zero overlap)
  - All Entry Points (EP 0..4, 6, 10..13, 32..43) strictly clear of all building AABBs (zero wall-stuck)
"""

import math
from pathlib import Path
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

GROUPS = (
    "0ad_macedon_sa30",
    "0ad_persia_sa30",
    "0ad_ptolemy_greek_sa30",
    "0ad_ships_siege_sa30",
)

SHIP_KEYWORDS = (
    "trireme",
    "quinquereme",
    "bireme",
    "pentekonter",
    "fishship",
    "fishing_boat",
    "merchant_ship",
    "persians_merchant",
)


def read_str(buf: bytes, o: int) -> tuple[str, int]:
    ln = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4 : o + 4 + ln].decode("latin1"), o + 4 + ln


def load_group_bboxes() -> dict[str, dict[str, tuple]]:
    """Return group_name -> {mesh_base: (xmin, xmax, ymin, ymax, zmin, zmax)} from Resource/*.brf."""
    out: dict[str, dict[str, tuple]] = {}
    for grp in GROUPS:
        buf = (RES_DIR / f"{grp}.brf").read_bytes()
        o = buf.find(b"\x04\x00\x00\x00mesh") + 8
        mc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        bboxes: dict[str, list] = {}
        for _ in range(mc):
            nm, o = read_str(buf, o)
            mf = struct.unpack_from("<I", buf, o)[0]
            o += 4
            _, o = read_str(buf, o)
            pc = struct.unpack_from("<I", buf, o)[0]
            o += 4
            if ".lod" not in nm:
                base = nm.split(".")[0]
                if base not in bboxes:
                    bboxes[base] = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
                bb = bboxes[base]
                for i in range(pc):
                    x, y, z = struct.unpack_from("<3f", buf, o + 12 * i)
                    if x < bb[0]:
                        bb[0] = x
                    if x > bb[1]:
                        bb[1] = x
                    if y < bb[2]:
                        bb[2] = y
                    if y > bb[3]:
                        bb[3] = y
                    if z < bb[4]:
                        bb[4] = z
                    if z > bb[5]:
                        bb[5] = z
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
        out[grp] = {k: tuple(v) for k, v in bboxes.items()}
    return out


def compute_z_place(mesh_name: str, zmin: float) -> float:
    """
    Ground-snap elevation on the zero-hill Z=0.000m flat plain:
      - Ships/boats (already Z-calibrated to zmin == 0.0 in BRF): lift +0.05m so keel never Z-fights ground
      - Elevated sub-structures with residual zmin > 0.01: snap -zmin
      - Standard buildings (doorstep calibrated at Z = 0.0 in BRF, underground skirt < 0): place at Z = 0.0
    """
    if any(k in mesh_name for k in SHIP_KEYWORDS):
        return max(0.05, -zmin + 0.05)
    if zmin > 0.01:
        return -zmin
    return 0.0


def priority_sort(names: list[str], priority_substrings: list[str]) -> list[str]:
    def rank(nm: str):
        for idx, sub in enumerate(priority_substrings):
            if sub in nm:
                return (idx, nm)
        return (len(priority_substrings), nm)

    return sorted(names, key=rank)


def rotated_extents(bb: tuple, yaw_deg: float) -> tuple[float, float, float, float]:
    xmin, xmax, ymin, ymax, _zmin, _zmax = bb
    if abs((yaw_deg % 360.0) - 180.0) < 1e-3:
        return (-xmax, -xmin, -ymax, -ymin)
    if abs(yaw_deg % 360.0) < 1e-3:
        return (xmin, xmax, ymin, ymax)
    raise ValueError(f"Only 0 or 180 yaw supported in grid layout, got {yaw_deg}")


def layout_zone_rows(
    ordered_meshes: list[str],
    bboxes: dict[str, tuple],
    x_start: float,
    x_end: float,
    y_front: float,
    y_dir: int,
    yaw_deg: float,
    gap_x: float = 5.5,
    street_y: float = 9.0,
):
    """
    Pack buildings cleanly in street-aligned rows without exceeding [min(x_start,x_end), max(x_start,x_end)].
    x_start -> x_end can run either West->East (x_start < x_end) or East->West (x_start > x_end)
    so showcase landmarks sit right next to the Central Avenue!
    Returns list of dicts: {mesh, px, py, pz, yaw, aabb=(wx0, wx1, wy0, wy1)}.
    """
    x_dir = 1 if x_end > x_start else -1
    max_span_x = abs(x_end - x_start)

    placements = []
    cur_row_y = y_front
    cur_x_used = 0.0
    row_max_depth = 0.0

    for mesh_name in ordered_meshes:
        bb = bboxes[mesh_name]
        lx0, lx1, ly0, ly1 = rotated_extents(bb, yaw_deg)
        w = lx1 - lx0
        d = ly1 - ly0
        assert w <= max_span_x, f"Prop {mesh_name} width {w:.1f}m exceeds zone width {max_span_x:.1f}m"

        if cur_x_used > 0.0 and (cur_x_used + w > max_span_x):
            # Advance to next street row
            cur_row_y += y_dir * (row_max_depth + street_y)
            cur_x_used = 0.0
            row_max_depth = 0.0

        if x_dir > 0:
            wx0 = x_start + cur_x_used
            px = wx0 - lx0
        else:
            wx1 = x_start - cur_x_used
            px = wx1 - lx1

        if y_dir > 0:
            # North quadrant: align south facade (wy0) onto street line cur_row_y
            py = cur_row_y - ly0
        else:
            # South quadrant: align north facade (wy1) onto street line cur_row_y
            py = cur_row_y - ly1

        pz = compute_z_place(mesh_name, bb[4])
        aabb = (px + lx0, px + lx1, py + ly0, py + ly1)
        placements.append({
            "mesh": mesh_name,
            "spr": f"spr_z0ad_{mesh_name}",
            "px": px,
            "py": py,
            "pz": pz,
            "yaw": yaw_deg,
            "aabb": aabb,
        })

        cur_x_used += w + gap_x
        if d > row_max_depth:
            row_max_depth = d

    return placements


def check_aabb_overlap(a: tuple, b: tuple, min_gap: float = 0.5) -> bool:
    return not (
        a[1] + min_gap <= b[0]
        or b[1] + min_gap <= a[0]
        or a[3] + min_gap <= b[2]
        or b[3] + min_gap <= a[2]
    )


def point_clear_of_all(x: float, y: float, placements: list[dict], margin: float = 2.8) -> bool:
    for p in placements:
        x0, x1, y0, y1 = p["aabb"]
        if (x0 - margin) <= x <= (x1 + margin) and (y0 - margin) <= y <= (y1 + margin):
            return False
    return True


def main():
    OUT_SCO_DIR.mkdir(parents=True, exist_ok=True)
    _, props_lower = load_id_map(ID_PROPS_PATH)
    grp_bboxes = load_group_bboxes()

    # 1023m x 1023m zero-hill flat plain centered at (500, 500)
    CX, CY = 500.0, 500.0
    all_placements: list[dict] = []

    # 1. Zone 1 (NW Quadrant): Macedon Royal Quarter (10 props, East->West from Central Ave X=468..45, Y=532..north)
    macedon_order = priority_sort(
        list(grp_bboxes["0ad_macedon_sa30"].keys()),
        [
            "macedonians_wonder",
            "macedonians_civic_centre",
            "macedonians_theater",
            "macedonians_temple",
            "macedonians_library",
            "macedonians_fortress",
            "macedonians_barracks",
            "macedonians_dock",
            "macedonians_pentekonter",
        ],
    )
    z1 = layout_zone_rows(
        macedon_order,
        grp_bboxes["0ad_macedon_sa30"],
        x_start=468.0,
        x_end=45.0,
        y_front=532.0,
        y_dir=+1,
        yaw_deg=180.0,
        gap_x=12.0,
        street_y=20.0,
    )
    all_placements.extend(z1)

    # 2. Zone 2 (NE Quadrant): Persia & Hanging Gardens Foliage/Water Quarter (36 props, West->East X=532..955, Y=532..north)
    persia_order = priority_sort(
        list(grp_bboxes["0ad_persia_sa30"].keys()),
        [
            "persians_gardens_struct",
            "persians_apadana",
            "persians_palace",
            "persians_hall",
            "persians_wall_gate",
            "persians_babylonian_tower",
            "persians_temple",
            "persians_shrine",
            "persians_stable_elephant",
            "persians_stable",
            "persians_lamassu",
            "persians_fortress",
            "persians_market",
            "persians_ice_house",
        ],
    )
    z2 = layout_zone_rows(
        persia_order,
        grp_bboxes["0ad_persia_sa30"],
        x_start=532.0,
        x_end=955.0,
        y_front=532.0,
        y_dir=+1,
        yaw_deg=180.0,
        gap_x=10.0,
        street_y=18.0,
    )
    all_placements.extend(z2)

    # 3. Zone 3 (SW + South-Central Megazone): Ptolemaic Egypt + Athens/Sparta/Hellenes (111 props, X=45..710, Y=468..south)
    ptol_greek_keys = list(grp_bboxes["0ad_ptolemy_greek_sa30"].keys())
    ptol_only = [k for k in ptol_greek_keys if "ptolemies" in k]
    greek_only = [k for k in ptol_greek_keys if "ptolemies" not in k]

    ptol_sorted = priority_sort(
        ptol_only,
        [
            "ptolemies_temple",
            "ptolemies_barracks",
            "ptolemies_fortress",
            "ptolemies_wonder",
            "ptolemies_lighthouse",
            "ptolemies_civic_centre",
            "ptolemies_market",
            "ptolemies_stable_elephant",
            "ptolemies_library",
            "ptolemies_theater",
        ],
    )
    greek_sorted = priority_sort(
        greek_only,
        [
            "athenians_propylaea",
            "athenians_gymnasium",
            "athenians_civil_centre",
            "athenians_parthenon",
            "athenians_wonder",
            "athenians_theater",
            "spartans_temple",
            "spartans_syssiton",
            "spartans_civic_centre",
            "hellenes_corral",
            "hellenes_theater",
            "hellenes_temple",
        ],
    )
    z3 = layout_zone_rows(
        ptol_sorted + greek_sorted,
        grp_bboxes["0ad_ptolemy_greek_sa30"],
        x_start=45.0,
        x_end=710.0,
        y_front=468.0,
        y_dir=-1,
        yaw_deg=0.0,
        gap_x=9.0,
        street_y=16.0,
    )
    all_placements.extend(z3)

    # 4. Zone 4 (SE Drydock & Siege Quadrant): 18 full-scale ships & siege engines (X=746..958, Y=468..south)
    ships_siege_order = priority_sort(
        list(grp_bboxes["0ad_ships_siege_sa30"].keys()),
        [
            "persians_siege_ram",
            "athenians_oxybeles",
            "ptolemies_lithobolos",
            "ptolemies_quinquereme",
            "ptolemies_trireme_ram",
            "athenians_trireme",
            "macedonians_trireme",
            "spartans_trireme",
            "ptolemies_trireme",
            "persians_bireme",
            "ptolemies_merchant_ship",
        ],
    )
    z4 = layout_zone_rows(
        ships_siege_order,
        grp_bboxes["0ad_ships_siege_sa30"],
        x_start=746.0,
        x_end=958.0,
        y_front=468.0,
        y_dir=-1,
        yaw_deg=0.0,
        gap_x=11.0,
        street_y=18.0,
    )
    all_placements.extend(z4)

    # Hard assertions on all 175 placements
    assert len(all_placements) == 175, f"Expected 175 placements, got {len(all_placements)}"
    unique_sprs = {p["spr"] for p in all_placements}
    assert len(unique_sprs) == 175, f"Duplicate props placed: {len(unique_sprs)}"

    for i in range(len(all_placements)):
        ax0, ax1, ay0, ay1 = all_placements[i]["aabb"]
        assert 25.0 <= ax0 and ax1 <= 995.0 and 25.0 <= ay0 and ay1 <= 995.0, (
            f"Prop {all_placements[i]['mesh']} out of flat map bounds: {all_placements[i]['aabb']}"
        )
        for j in range(i + 1, len(all_placements)):
            assert not check_aabb_overlap(all_placements[i]["aabb"], all_placements[j]["aabb"], min_gap=3.5), (
                f"AABB overlap between {all_placements[i]['mesh']} and {all_placements[j]['mesh']}"
            )

    objs = []
    for p in all_placements:
        objs.append(make_prop(props_lower, p["spr"], p["px"], p["py"], p["pz"], yaw_deg=p["yaw"]))

    # Locate key showcase landmarks dynamically so teleport EPs face them dead-on from the wide avenue!
    by_mesh = {p["mesh"]: p for p in all_placements}
    mac_wonder = by_mesh["structures_macedonians_wonder"]
    per_garden = by_mesh["structures_persians_gardens_struct"]
    pto_temple = by_mesh["structures_ptolemies_temple"]
    ath_propyl = by_mesh["structures_athenians_propylaea"]

    # Central Hub landmark statue & avenue fire braziers
    objs.append(make_prop(props_lower, "spr_statue_postament", CX, CY, -0.10, yaw_deg=180.0, sx=1.8, sy=1.8, sz=1.8))
    objs.append(make_prop(props_lower, "spr_athenastatue01", CX, CY, 3.00, yaw_deg=180.0, sx=1.2, sy=1.2, sz=1.2))
    for offset in (-240.0, -160.0, -80.0, 80.0, 160.0, 240.0):
        # East-West Triumphal Avenue fire urns (Y = 480 and Y = 520)
        for by_u in (520.0, 480.0):
            if point_clear_of_all(CX + offset, by_u, all_placements, margin=3.0):
                objs.append(make_prop(props_lower, "spr_urn02", CX + offset, by_u, 0.0, yaw_deg=0.0))
                objs.append(make_prop(props_lower, "spr_fire_big", CX + offset, by_u, 1.65, yaw_deg=0.0))

    # Entry Points:
    # EP 0: Central Hub facing North toward Athena statue & Zone 1/2 avenues
    ep_specs = [
        (0, CX, CY - 16.0, 0.14, 0.0),
        # EP 1: Zone 1 Macedon (in avenue south of Macedon Wonder, facing North 0 deg)
        (1, mac_wonder["px"], mac_wonder["aabb"][2] - 11.0, 0.14, 0.0),
        # EP 2: Zone 2 Persia & Hanging Gardens (in avenue south of Hanging Gardens, facing North 0 deg)
        (2, per_garden["px"], per_garden["aabb"][2] - 12.0, 0.14, 0.0),
        # EP 3: Zone 3A Ptolemaic Egypt (in avenue north of Ptolemaic Temple & Barracks murals, facing South 180 deg)
        (3, pto_temple["px"], pto_temple["aabb"][3] + 11.0, 0.14, 180.0),
        # EP 6: Zone 3B Athens/Sparta/Greece (in 16m-wide street directly north of Athenian Propylaea, facing South 180 deg)
        (6, ath_propyl["px"], ath_propyl["aabb"][3] + 8.0, 0.14, 180.0),
        # EP 4: Zone 4 Naval Drydock & Siege Arsenal (in avenue north of siege & 50m warships, facing South 180 deg)
        (4, 780.0, 482.0, 0.14, 180.0),
        # EP 10..13: Central Hub tour vehicles (Golden Quadriga, Persian Scythed Biga, 2 fast horses)
        (10, CX - 11.0, CY - 10.0, 0.14, 0.0),
        (11, CX + 11.0, CY - 10.0, 0.14, 0.0),
        (12, CX - 6.0, CY - 16.0, 0.14, 0.0),
        (13, CX + 6.0, CY - 16.0, 0.14, 0.0),
    ]

    # EP 32..43: 12 strolling walkers along the Central Cross-Avenues & Harbor Boulevard (100% clear)
    walker_coords = [
        (420.0, 500.0, 90.0),
        (330.0, 500.0, -90.0),
        (240.0, 500.0, 90.0),
        (580.0, 500.0, -90.0),
        (670.0, 500.0, 90.0),
        (760.0, 500.0, -90.0),
        (500.0, 560.0, 0.0),
        (500.0, 640.0, 180.0),
        (500.0, 720.0, 0.0),
        (728.0, 430.0, 180.0),
        (728.0, 340.0, 0.0),
        (728.0, 250.0, 180.0),
    ]
    for idx, (wx, wy, wyaw) in enumerate(walker_coords):
        ep_specs.append((32 + idx, wx, wy, 0.14, wyaw))

    for ep_no, ex, ey, ez, eyaw in ep_specs:
        assert point_clear_of_all(ex, ey, all_placements, margin=3.0), (
            f"EP {ep_no} at ({ex:.1f}, {ey:.1f}) is too close to a building AABB!"
        )
        objs.append(make_ep(ep_no, ex, ey, ez, yaw_deg=eyaw))

    # Build connected 36x36 flat AIMesh grid spanning [40..940] x [40..940] (step 25m, Z=0.0)
    ai = AIMeshBuilder()
    xs = [40.0 + i * 25.0 for i in range(37)]
    ys = [40.0 + i * 25.0 for i in range(37)]
    ai.add_world_grid(xs, ys, 0.0)
    ai_bytes = ai.pack()
    gp_bytes = build_ground_paint_section(205, 205)
    tail = struct.pack("<I", len(ai_bytes)) + ai_bytes + gp_bytes

    out_path = OUT_SCO_DIR / "scn_0ad_open_air_museum.sco"
    write_sco(out_path, -717, 4, objs, tail)

    all_xs = [c for p in all_placements for c in (p["aabb"][0], p["aabb"][1])]
    all_ys = [c for p in all_placements for c in (p["aabb"][2], p["aabb"][3])]
    print(
        f"[SCO] Wrote {out_path.name}: {len(objs)} total objs (175/175 unique 0 A.D. props, "
        f"bounds X=[{min(all_xs):.1f},{max(all_xs):.1f}] Y=[{min(all_ys):.1f},{max(all_ys):.1f}], "
        f"0 overlaps, {len(ep_specs)} clean EPs, ai_mesh={len(ai_bytes)} B / {len(ai.faces)} quads)"
    )


if __name__ == "__main__":
    main()
