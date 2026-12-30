#!/usr/bin/env python3
"""
Idempotent .sco scene builder & cross-mod remapper for Alexander_test:
  1. SceneObj/scn_chariot_hippodrome_olympia.sco
     Remapped from ACAN-v1.0.1.4/SceneObj/scn_horse_race_arena_olympia.sco
     - Preserves exact magic, ver, 77 Entry Points (EP 0, 8..14, 18..27, 48..57, spectators),
       and original tail (AI Mesh + ground_paint) byte-for-byte.
     - Remaps ot == 0 scene props by lowercase name against Alexander_test/module_system/ID_scene_props.py.
     - Drops ot == 2 items and spr_wall_painting_easteregg*.
  2. SceneObj/scn_chariot_proving_ground.sco
     Clean 500x500m flat proving ground with connected 16x16 AIMesh grid (320x320m navigable):
     - EP 0: Player spawn (0, -30, 0.14) facing +Y
     - Zone A (Y=-10, X=-50..+50): 11 live Chariot/Wagon stalls (EP 10..20) + 4 archers/javelineers
       (EP 21..24) + patrolling AI Quadriga oval loop (EP 25..28)
     - Zone B (X=-75, Y=-25..+35): PF_1.0 hitchable carts, spare saddle horses (EP 29..30),
       static wagons, and 1860 free-deck steerable ferry/raft platforms
     - Zone C (X=0, Y=+45..+95): Scythed Blade & Trample Phalanx Target Lane (EP 31..35)
     - Zone D (X=+80, Y=+40..+110): Open Skirmish Field (EP 40..47) + Athena landmark
"""

import math
import pathlib
import re
import struct

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
MOD_DIR = TOOLS_DIR.parent
MODULES_DIR = MOD_DIR.parent
ID_PROPS_PATH = MOD_DIR / "module_system" / "ID_scene_props.py"
ACAN_HIPPO_SCO = MODULES_DIR / "ACAN-v1.0.1.4" / "SceneObj" / "scn_horse_race_arena_olympia.sco"
OUT_SCO_DIR = MOD_DIR / "SceneObj"


def load_id_map(path: pathlib.Path):
    exact = {}
    lower = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = pat.match(line.strip())
        if m:
            name, idx = m.group(1), int(m.group(2))
            exact[name] = idx
            lower[name.lower()] = (name, idx)
    return exact, lower


def parse_sco(path: pathlib.Path):
    data = path.read_bytes()
    pos = 0
    magic = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    if magic == -717:
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
    else:
        ver, nobj = 0, magic
    objs = []
    for _ in range(nobj):
        ot, sid = struct.unpack_from("<ii", data, pos)
        pos += 8
        em = data[pos : pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos : pos + slen].decode("latin1", "replace")
        pos += slen
        v1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        v2 = 0
        sc = None
        if ver > 1:
            v2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        if ver > 2:
            sc = data[pos : pos + 12]
            pos += 12
        objs.append([ot, sid, em, sname, v1, v2, sc])
    return magic, ver, objs, data[pos:]


def write_sco(path: pathlib.Path, magic: int, ver: int, objs: list, tail: bytes):
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, em, sname, v1, v2, sc in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(em)
        sb = sname.encode("latin1")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", v1))
        if ver > 1:
            out.extend(struct.pack("<i", v2))
        if ver > 2:
            out.extend(sc if sc is not None else struct.pack("<3f", 1.0, 1.0, 1.0))
    out.extend(tail)
    path.write_bytes(bytes(out))


def make_mat(x: float, y: float, z: float, yaw_deg: float = 0.0) -> bytes:
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    return struct.pack("<I12f", 0, ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, x, y, z)


def make_prop(props_lower, name: str, x: float, y: float, z: float, yaw_deg: float = 0.0, sx=1.0, sy=1.0, sz=1.0):
    hit = props_lower.get(name.lower())
    assert hit is not None, f"Missing prop {name!r} in ID_scene_props.py"
    exact_name, sid = hit
    return [0, sid, make_mat(x, y, z, yaw_deg), exact_name, 0, 0, struct.pack("<3f", sx, sy, sz)]


def make_ep(ep_no: int, x: float, y: float, z: float, yaw_deg: float = 0.0):
    # Warband SCO rule: for ot==1 (Entry Point), sid MUST be 0 and EP index stored in v1!
    return [1, 0, make_mat(x, y, z, yaw_deg), "", ep_no, 0, struct.pack("<3f", 1.0, 1.0, 1.0)]


class AIMeshBuilder:
    def __init__(self):
        self.verts = []
        self.vert_map = {}
        self.edges = []
        self.edge_map = {}
        self.faces = []

    def add_vert(self, x: float, y: float, z: float) -> int:
        key = (round(x * 20), round(y * 20), round(z * 20))
        idx = self.vert_map.get(key)
        if idx is not None:
            return idx
        idx = len(self.verts)
        self.verts.append((float(x), float(y), float(z)))
        self.vert_map[key] = idx
        return idx

    def add_edge(self, v0: int, v1: int) -> int:
        key = (v0, v1) if v0 < v1 else (v1, v0)
        idx = self.edge_map.get(key)
        if idx is not None:
            return idx
        idx = len(self.edges)
        self.edges.append((0xFFFFFFFF, v0, v1, 0xFFFFFFFF, 0xFFFFFFFF))
        self.edge_map[key] = idx
        return idx

    def add_quad(self, p0, p1, p2, p3):
        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
        bx, by = p2[0] - p0[0], p2[1] - p0[1]
        if ax * by - ay * bx < 0:
            p1, p3 = p3, p1
        vs = [self.add_vert(*p) for p in (p0, p1, p2, p3)]
        if len(set(vs)) < 4:
            return
        es = [
            self.add_edge(vs[0], vs[1]),
            self.add_edge(vs[1], vs[2]),
            self.add_edge(vs[2], vs[3]),
            self.add_edge(vs[3], vs[0]),
        ]
        self.faces.append((4, tuple(vs), tuple(es), 1, 0))

    def add_world_grid(self, xs, ys, z: float):
        for j in range(len(ys) - 1):
            y0, y1 = ys[j], ys[j + 1]
            for i in range(len(xs) - 1):
                x0, x1 = xs[i], xs[i + 1]
                self.add_quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))

    def pack(self) -> bytes:
        out = bytearray()
        out.extend(struct.pack("<I", len(self.verts)))
        for x, y, z in self.verts:
            out.extend(struct.pack("<3f", x, y, z))
        out.extend(struct.pack("<I", len(self.edges)))
        for e in self.edges:
            out.extend(struct.pack("<5I", *e))
        out.extend(struct.pack("<I", len(self.faces)))
        for n, vs, es, f_unk, f_extra in self.faces:
            out.extend(struct.pack("<I", n))
            out.extend(struct.pack(f"<{n}I", *vs))
            out.extend(struct.pack(f"<{n}I", *es))
            out.extend(struct.pack("<2I", f_unk, f_extra))
        return bytes(out)


GROUND_PAINT_MAGIC = -11873882  # 0xFF4AD1A6 (ground_paint_saved_magic)
GROUND_PAINT_LAYERS = [
    (0, "gray_stone"),
    (1, "brown_stone"),
    (2, "turf"),
    (3, "steppe"),
    (4, "snow"),
    (5, "earth"),
    (6, "desert"),
    (7, "forest"),
    (8, "pebbles"),
    (9, "village"),
    (10, "path"),
    (-7793, "ground_elevation"),
    (-12565, "ground_leveling"),
]


def _encode_gp_rle(values: list, is_float: bool) -> bytes:
    """Encode nx*ny ground_paint cells into Warband's exact (skip, plen + data) RLE stream."""
    total = len(values)
    nonzero = (lambda v: abs(v) > 1e-6) if is_float else (lambda v: v != 0)
    out = bytearray()
    i = 0
    while i < total and not nonzero(values[i]):
        i += 1
    out.extend(struct.pack("<I", i))
    while i < total:
        j = i
        while j < total and nonzero(values[j]):
            j += 1
        plen = j - i
        out.extend(struct.pack("<I", plen))
        if is_float:
            out.extend(struct.pack(f"<{plen}f", *values[i:j]))
        else:
            out.extend(bytes(int(v) & 0xFF for v in values[i:j]))
        i = j
        if i >= total:
            break
        k = i
        while k < total and not nonzero(values[k]):
            k += 1
        out.extend(struct.pack("<I", k - i))
        i = k
    return bytes(out)


def build_ground_paint_section(nx: int, ny: int, layer_grids: dict[str, list] | None = None) -> bytes:
    """Build a valid Warband 13-layer ground_paint section with 0xFF4AD1A6 magic."""
    total = nx * ny
    layer_grids = layer_grids or {}
    payload = bytearray()
    payload.extend(struct.pack("<III", len(GROUND_PAINT_LAYERS), nx, ny))
    for lid, lname in GROUND_PAINT_LAYERS:
        lb = lname.encode("latin1")
        payload.extend(struct.pack("<iI", lid, len(lb)))
        payload.extend(lb)
        grid = layer_grids.get(lname)
        if grid is None:
            payload.extend(struct.pack("<I", 0))
            continue
        assert len(grid) == total, f"Layer {lname} len {len(grid)} != {total}"
        is_float = lid == -7793
        nonzero = any((abs(v) > 1e-6 if is_float else v != 0) for v in grid)
        if not nonzero:
            payload.extend(struct.pack("<I", 0))
        else:
            assert lid != -12565, "ground_leveling RLE takes 4-byte RGB0; leave empty unless provided raw"
            payload.extend(struct.pack("<I", 1))
            payload.extend(_encode_gp_rle(grid, is_float=is_float))
    return struct.pack("<iI", GROUND_PAINT_MAGIC, len(payload)) + bytes(payload)


def build_hippodrome(props_lower):
    magic, ver, objs, tail = parse_sco(ACAN_HIPPO_SCO)
    out_objs = []
    dropped_easter = 0
    dropped_items = 0
    dropped_missing = []
    for ot, sid, em, sname, v1, v2, sc in objs:
        if ot == 2:
            dropped_items += 1
            continue
        if ot == 0:
            sl = sname.lower()
            if "easteregg" in sl:
                dropped_easter += 1
                continue
            hit = props_lower.get(sl)
            if hit is None:
                dropped_missing.append(sname)
                continue
            out_objs.append([0, hit[1], em, hit[0], v1, v2, sc])
        elif ot == 1:
            # Force sid == 0 rule cleanly
            out_objs.append([1, 0, em, "", v1, v2, sc])
        else:
            out_objs.append([ot, sid, em, sname, v1, v2, sc])

    out_path = OUT_SCO_DIR / "scn_chariot_hippodrome_olympia.sco"
    write_sco(out_path, magic, ver, out_objs, tail)
    print(f"[SCO] Wrote {out_path.name}: {len(out_objs)} objs (dropped easter={dropped_easter}, ot2={dropped_items}, missing={dropped_missing})")


def build_proving_ground(props_lower):
    CX, CY = 210.0, 210.0
    objs = []

    # Player spawn EP 0 overlooking all 11 chariots in Zone A
    objs.append(make_ep(0, CX + 0.0, CY - 30.0, 0.14, yaw_deg=0.0))

    # --- Zone A: 11 Live Chariot & Ox/Caravan Wagon Showroom (Y=CY-10, X=CX-50..CX+50, step 10m) ---
    for idx in range(11):
        ep_no = 10 + idx
        x = -50.0 + idx * 10.0
        objs.append(make_ep(ep_no, CX + x, CY - 10.0, 0.14, yaw_deg=0.0))
        # Stall divider barriers between stalls
        objs.append(make_prop(props_lower, "spr_arena_barrier_a", CX + x - 5.0, CY - 10.0, 0.0, yaw_deg=90.0))
    # Final right-end divider + flanking fire urns
    objs.append(make_prop(props_lower, "spr_arena_barrier_a", CX + 55.0, CY - 10.0, 0.0, yaw_deg=90.0))
    for bx in (-55.0, -25.0, 0.0, 25.0, 55.0):
        objs.append(make_prop(props_lower, "spr_urn02", CX + bx, CY - 20.0, 0.0, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", CX + bx, CY - 20.0, 1.65, yaw_deg=0.0))

    # 4 friendly chariot archers / javelineers near player (EP 21..24)
    for i, ax in enumerate((-6.0, -2.0, 2.0, 6.0)):
        objs.append(make_ep(21 + i, CX + ax, CY - 22.0, 0.14, yaw_deg=0.0))

    # Patrolling AI friendly Quadriga oval loop (EP 25..28) in front-right clearing
    objs.append(make_ep(25, CX - 35.0, CY + 15.0, 0.14, yaw_deg=-90.0))
    objs.append(make_ep(26, CX + 35.0, CY + 15.0, 0.14, yaw_deg=0.0))
    objs.append(make_ep(27, CX + 35.0, CY + 35.0, 0.14, yaw_deg=90.0))
    objs.append(make_ep(28, CX - 35.0, CY + 35.0, 0.14, yaw_deg=180.0))

    # --- Zone B: PF_1.0 Hitchable Carts & 1860 Free-Deck Steerable Platforms (X=CX-78) ---
    objs.append(make_prop(props_lower, "spr_pw_cart_a",       CX - 75.0, CY - 20.0, 1.15, yaw_deg=0.0))
    objs.append(make_prop(props_lower, "spr_pw_cart_b",       CX - 75.0, CY - 10.0, 1.15, yaw_deg=0.0))
    objs.append(make_prop(props_lower, "spr_pw_hand_cart",    CX - 75.0, CY +  0.0, 0.90, yaw_deg=0.0))
    objs.append(make_prop(props_lower, "spr_pw_wheelbarrow",  CX - 75.0, CY +  7.0, 0.85, yaw_deg=0.0))
    objs.append(make_prop(props_lower, "spr_scythian_wagon",  CX - 88.0, CY -  5.0, 0.00, yaw_deg=90.0))
    objs.append(make_prop(props_lower, "spr_winery_wine_cart_loaded", CX - 88.0, CY + 10.0, 0.00, yaw_deg=90.0))
    objs.append(make_prop(props_lower, "spr_winery_wine_cart_empty",  CX - 88.0, CY + 18.0, 0.00, yaw_deg=90.0))
    # Spare saddle horses for hitching PF carts (EP 29..30)
    objs.append(make_ep(29, CX - 68.0, CY - 20.0, 0.14, yaw_deg=0.0))
    objs.append(make_ep(30, CX - 68.0, CY - 10.0, 0.14, yaw_deg=0.0))
    # Free-deck 1860 steerable multi-passenger platforms (raised slightly so floor is flush & walkable)
    objs.append(make_prop(props_lower, "spr_pw_ferry_boat", CX - 76.0, CY + 28.0, 0.45, yaw_deg=0.0))
    objs.append(make_prop(props_lower, "spr_wd_raft",       CX - 92.0, CY + 28.0, 0.45, yaw_deg=0.0))

    # --- Zone C: Scythed Blade & Trample Phalanx Target Lane (X=CX, Y=CY+48..CY+92) ---
    for i, ty in enumerate((48.0, 59.0, 70.0, 81.0, 92.0)):
        objs.append(make_ep(31 + i, CX + 0.0, CY + ty, 0.14, yaw_deg=180.0))
    # Lane side markers
    for ly in (45.0, 65.0, 85.0, 100.0):
        objs.append(make_prop(props_lower, "spr_urn02",    CX - 14.0, CY + ly, 0.0, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", CX - 14.0, CY + ly, 1.65, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_urn02",    CX + 14.0, CY + ly, 0.0, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", CX + 14.0, CY + ly, 1.65, yaw_deg=0.0))

    # --- Zone D: Open 4v4 AI Chariot Skirmish Field (X=CX+70..CX+105, Y=CY+40..CY+110) ---
    for i in range(4):
        objs.append(make_ep(40 + i, CX + 68.0 + i * 10.0, CY + 42.0, 0.14, yaw_deg=0.0))
        objs.append(make_ep(44 + i, CX + 68.0 + i * 10.0, CY + 106.0, 0.14, yaw_deg=180.0))

    # Classical landmark statues framing the proving ground
    objs.append(make_prop(props_lower, "spr_statue_postament", CX + 0.0, CY + 118.0, -0.10, yaw_deg=180.0, sx=2.0, sy=2.0, sz=2.0))
    objs.append(make_prop(props_lower, "spr_athenastatue01",   CX + 0.0, CY + 118.0,  3.30, yaw_deg=180.0, sx=1.2, sy=1.2, sz=1.2))
    objs.append(make_prop(props_lower, "spr_b_circussevulus_t4", CX + 125.0, CY + 72.0, 0.0, yaw_deg=-90.0))

    # --- Zone E: 11 Phase-2 Cross-Era Vehicles (Chu + 1866/ACWR + DZB Modern, Y=CY-48, X=CX-50..CX+50) ---
    for idx in range(11):
        ep_no = 50 + idx
        x = -50.0 + idx * 10.0
        objs.append(make_ep(ep_no, CX + x, CY - 48.0, 0.14, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_arena_barrier_a", CX + x - 5.0, CY - 48.0, 0.0, yaw_deg=90.0))
    objs.append(make_prop(props_lower, "spr_arena_barrier_a", CX + 55.0, CY - 48.0, 0.0, yaw_deg=90.0))
    for bx in (-55.0, -25.0, 0.0, 25.0, 55.0):
        objs.append(make_prop(props_lower, "spr_urn02", CX + bx, CY - 58.0, 0.0, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", CX + bx, CY - 58.0, 1.65, yaw_deg=0.0))

    # Connected 16x16 flat AIMesh grid (50..370m centered at (210,210), Z=0.0)
    ai = AIMeshBuilder()
    xs = [CX - 160.0 + i * 20.0 for i in range(17)]
    ys = [CY - 160.0 + i * 20.0 for i in range(17)]
    ai.add_world_grid(xs, ys, 0.0)
    ai_bytes = ai.pack()
    gp_bytes = build_ground_paint_section(211, 211)
    tail = struct.pack("<I", len(ai_bytes)) + ai_bytes + gp_bytes

    out_path = OUT_SCO_DIR / "scn_chariot_proving_ground.sco"
    write_sco(out_path, -717, 4, objs, tail)
    print(f"[SCO] Wrote {out_path.name}: {len(objs)} objs, ai_mesh={len(ai_bytes)} B ({len(ai.faces)} quads)")


def build_mountain_trial(props_lower):
    src_sco = OUT_SCO_DIR / "scn_multi_scene_2.sco"
    magic, ver, _orig_objs, tail = parse_sco(src_sco)
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    nv = struct.unpack_from("<I", tail, 4)[0]
    assert ai_sz > 100000 and nv > 1000, f"Unexpected AIMesh in {src_sco}: ai_sz={ai_sz}, nv={nv}"
    verts = [struct.unpack_from("<3f", tail, 8 + 12 * i) for i in range(nv)]

    def snap_z(x: float, y: float) -> float:
        return min(verts, key=lambda pt: (pt[0] - x) ** 2 + (pt[1] - y) ** 2)[2]

    # Strip all village buildings/walls/fences for wide open hillside vehicle testing
    objs = []
    CX, CY = 156.0, 154.0

    # Player spawn EP 0
    objs.append(make_ep(0, CX, CY - 18.0, snap_z(CX, CY - 18.0) + 0.15, yaw_deg=0.0))

    # 11 classical vehicles at EP 10..20 (8.0m spacing across central saddle)
    for idx in range(11):
        x = CX - 40.0 + idx * 8.0
        y = CY - 6.0
        objs.append(make_ep(10 + idx, x, y, snap_z(x, y) + 0.15, yaw_deg=0.0))

    # 11 cross-era vehicles at EP 50..60 (8.0m spacing behind player)
    for idx in range(11):
        x = CX - 40.0 + idx * 8.0
        y = CY - 28.0
        objs.append(make_ep(50 + idx, x, y, snap_z(x, y) + 0.15, yaw_deg=0.0))

    # 4 friendly archers/javelineers near EP 0
    for i, ax in enumerate((-6.0, -2.0, 2.0, 6.0)):
        x, y = CX + ax, CY - 14.0
        objs.append(make_ep(21 + i, x, y, snap_z(x, y) + 0.15, yaw_deg=0.0))

    # Hillside patrol Quadriga loop climbing western +22m ridge and descending eastern +11m valley
    patrol_pts = [
        (25, CX - 56.0, CY + 24.0, 0.0),
        (26, CX - 44.0, CY + 54.0, -90.0),
        (27, CX + 44.0, CY + 48.0, 180.0),
        (28, CX + 36.0, CY - 42.0, 90.0),
    ]
    for ep_no, x, y, yaw in patrol_pts:
        objs.append(make_ep(ep_no, x, y, snap_z(x, y) + 0.15, yaw_deg=yaw))

    # Spare saddle horses (EP 29..30) + PF_1.0 hitchable carts snapped to terrain
    for ep_no, y in ((29, CY - 16.0), (30, CY - 8.0)):
        x = CX - 48.0
        objs.append(make_ep(ep_no, x, y, snap_z(x, y) + 0.15, yaw_deg=0.0))
    for pname, y, dz in (
        ("spr_pw_cart_a", CY - 16.0, 1.15),
        ("spr_pw_cart_b", CY - 8.0, 1.15),
        ("spr_pw_hand_cart", CY + 0.0, 0.90),
        ("spr_pw_wheelbarrow", CY + 6.0, 0.85),
    ):
        x = CX - 55.0
        objs.append(make_prop(props_lower, pname, x, y, snap_z(x, y) + dz, yaw_deg=0.0))

    # Hillside phalanx target lane ascending the slope (EP 31..35)
    for i in range(5):
        x = CX - 25.0
        y = CY + 20.0 + i * 10.0
        objs.append(make_ep(31 + i, x, y, snap_z(x, y) + 0.15, yaw_deg=180.0))

    # 4v4 ridge skirmish wave (EP 40..47)
    for i in range(4):
        x = CX - 15.0 + i * 12.0
        y_f = CY + 25.0
        y_e = CY + 70.0
        objs.append(make_ep(40 + i, x, y_f, snap_z(x, y_f) + 0.15, yaw_deg=0.0))
        objs.append(make_ep(44 + i, x, y_e, snap_z(x, y_e) + 0.15, yaw_deg=180.0))

    # 4 hilltop beacon landmarks marking ridge crests & valleys
    for bx, by in (
        (104.0, 184.0),  # western +26.7m ridge crest
        (104.0, 144.0),  # southwest +21.6m shoulder
        (164.0, 224.0),  # northern +18.4m hill crest
        (204.0, 204.0),  # eastern +11.1m valley overlook
    ):
        bz = snap_z(bx, by)
        objs.append(make_prop(props_lower, "spr_urn02", bx, by, bz, yaw_deg=0.0))
        objs.append(make_prop(props_lower, "spr_fire_big", bx, by, bz + 1.65, yaw_deg=0.0))

    out_path = OUT_SCO_DIR / "scn_chariot_mountain_trial.sco"
    write_sco(out_path, magic, ver, objs, tail)
    print(f"[SCO] Wrote {out_path.name}: {len(objs)} objs, ai_mesh={ai_sz} B ({nv} hillside verts)")


def main():
    OUT_SCO_DIR.mkdir(parents=True, exist_ok=True)
    _, props_lower = load_id_map(ID_PROPS_PATH)
    build_hippodrome(props_lower)
    build_proving_ground(props_lower)
    build_mountain_trial(props_lower)


if __name__ == "__main__":
    main()
