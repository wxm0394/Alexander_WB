#!/usr/bin/env python3
"""
Build unified, zero-WSE2, Linux OpenGL-safe Warband 1.174 chariot & vehicle asset pack
for Alexander_test from 4 local source mods:
  1. ACAN-v1.0.1.4 (baseline rigged teams, 18-frame unified chariots, wreckage, Hippodrome monuments, animations)
  2. Imperia       (Persian/Hellenic/Scythian/Celtic scythed chariots, ox war wagon, covered caravan wagon, icons, sounds)
  3. PF_1.0        (interactive hitchable carts, wheelbarrows, free-deck ferry boat)
  4. Wedding Dance (riveted spiked war chariot, classic lion chariot, raft, whip/grind/crash/horn sounds)

Outputs:
  - Sounds/*.wav, *.ogg (lowercase target names)
  - Textures/chr_<mod>_<name>.dds (all-lowercase copies, zero collisions)
  - Resource/chariot_pack_mat.brf  (texture + sanitized skin/static material split)
  - Resource/chariot_pack_geo.brf  (meshes + 18-frame spinning wheel anims + collision bodies)
  - Resource/chariot_pack_anim.brf (chariot_1 + animation_circus_1 skeleton_anim)
"""

from collections import deque
import math
import pathlib
import shutil
import struct
import sys

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
MOD_DIR = TOOLS_DIR.parent
MODULES_DIR = MOD_DIR.parent
GAME_DIR = MODULES_DIR.parent
COMMON_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

ACAN_DIR = MODULES_DIR / "ACAN-v1.0.1.4"
IMP_DIR = MODULES_DIR / "Imperia"
PF_DIR = MODULES_DIR / "PF_1.0"
WD_DIR = MODULES_DIR / "The Wedding Dance"
CSK_DIR = MODULES_DIR / "China Seven Kigdoms of War v. 0.81"
W1866_DIR = MODULES_DIR / "1866 Wsetern Remastered CN"
ACWR_DIR = MODULES_DIR / "The American Civil War Mod Revived"
DZB_DIR = MODULES_DIR / "dazaibianMG"
PARA_DIR = MODULES_DIR / "The Parabellum v1.2"
BW_DIR = MODULES_DIR / "Barbed Wire"
DP09_DIR = MODULES_DIR / "Das Parabellum v0.9a"
BOR_DIR = MODULES_DIR / "Bones of Ragnvald"
DAG_DIR = MODULES_DIR / "Daggerfall"

OUT_RES = MOD_DIR / "Resource"
OUT_TEX = MOD_DIR / "Textures"
OUT_SND = MOD_DIR / "Sounds"

SNS_TOOLS = MODULES_DIR / "SnS_remake" / "tools"
sys.path.insert(0, str(SNS_TOOLS))
import fix_galvanic_and_falcon_hood as brf_helper  # noqa: E402
import import_tihr_naval_interiors as itn  # noqa: E402


def pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def read_str(buf: bytes, o: int):
    ln = struct.unpack_from("<I", buf, o)[0]
    o += 4
    return buf[o : o + ln].decode("latin1"), o + ln


def make_tex_raw(name: str, flags: int = 0) -> bytes:
    return pack_tag(name) + struct.pack("<I", flags)


def make_mat_raw(name: str, flags: int, shader: str, d1: str, d2: str, bp: str, ev: str, sp: str, tail16: bytes) -> bytes:
    return b"".join([
        pack_tag(name),
        struct.pack("<I", flags),
        pack_tag(shader),
        pack_tag(d1 or "none"),
        pack_tag(d2 or "none"),
        pack_tag(bp or "none"),
        pack_tag(ev or "none"),
        pack_tag(sp or "none"),
        tail16,
    ])


def write_brf(path: pathlib.Path, sections) -> None:
    out = [pack_tag("rfver "), struct.pack("<I", 1)]
    for sec_name, recs in sections:
        if not recs:
            continue
        out.append(pack_tag(sec_name))
        out.append(struct.pack("<I", len(recs)))
        out.extend(recs)
    out.append(pack_tag("end"))
    path.write_bytes(b"".join(out))


# ---------------------------------------------------------------------------
# BRF mesh / body / skeleton_anim parsers & transforms
# ---------------------------------------------------------------------------

def parse_all_meshes_in_brf(path: pathlib.Path):
    """Return dict base_name -> list of unpacked mesh dicts (skipping .lod)."""
    buf = path.read_bytes()
    p = buf.find(b"\x04\x00\x00\x00mesh")
    if p < 0:
        return {}
    o = p + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    out = {}
    for _ in range(cnt):
        start = o
        name, o = read_str(buf, o)
        mf = struct.unpack_from("<I", buf, o)[0]
        o += 4
        _mat, o = read_str(buf, o)
        pc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * pc
        bc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _ in range(bc):
            ec = struct.unpack_from("<I", buf, o + 4)[0]
            o += 8 + 8 * ec
        ef = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _ in range(ef):
            o += 4
            epc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * epc
            enc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * enc
        vc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        wb = bool(mf & 0x20000)
        tan = bool(mf & 0x10000)
        stride = (28 + (13 if tan else 0)) if wb else 36
        o += stride * vc
        tc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * tc
        end = o
        if ".lod" in name.lower():
            continue
        m = brf_helper.unpack_mesh_full(buf[start:end])
        base = name.split(".")[0]
        out.setdefault(base, []).append(m)
    return out


def clone_mesh(m: dict) -> dict:
    return {
        "name": m["name"],
        "flags": m["flags"],
        "mat": m["mat"],
        "pos": list(m["pos"]),
        "bones": [(bid, list(entries)) for bid, entries in m["bones"]],
        "ef_cnt": m["ef_cnt"],
        "ef_bytes": m["ef_bytes"],
        "vtx_raw": list(m["vtx_raw"]),
        "tris": list(m["tris"]),
    }


def translate_mesh(m: dict, dx: float, dy: float, dz: float) -> dict:
    nm = clone_mesh(m)
    nm["pos"] = [(x + dx, y + dy, z + dz) for (x, y, z) in nm["pos"]]
    if nm["ef_cnt"] > 0 and nm["ef_bytes"]:
        eb = nm["ef_bytes"]
        eo = 0
        out = bytearray()
        for _ in range(nm["ef_cnt"]):
            ft = struct.unpack_from("<I", eb, eo)[0]
            eo += 4
            pc = struct.unpack_from("<I", eb, eo)[0]
            eo += 4
            out += struct.pack("<II", ft, pc)
            for _k in range(pc):
                x, y, z = struct.unpack_from("<3f", eb, eo)
                eo += 12
                out += struct.pack("<3f", x + dx, y + dy, z + dz)
            nc = struct.unpack_from("<I", eb, eo)[0]
            eo += 4
            out += struct.pack("<I", nc)
            out += eb[eo : eo + 12 * nc]
            eo += 12 * nc
        nm["ef_bytes"] = bytes(out)
    return nm


def tilt_mesh_destroyed(m: dict, deg_x: float = 0.0, deg_y: float = 0.0) -> dict:
    """Apply a subtle wreckage tilt around mesh center for destroyed static props."""
    nm = clone_mesh(m)
    nm["ef_cnt"] = 0
    nm["ef_bytes"] = b""
    if not nm["pos"]:
        return nm
    cx = sum(p[0] for p in nm["pos"]) / len(nm["pos"])
    cy = sum(p[1] for p in nm["pos"]) / len(nm["pos"])
    cz = sum(p[2] for p in nm["pos"]) / len(nm["pos"])
    ax = math.radians(deg_x)
    ay = math.radians(deg_y)
    cxr, sxr = math.cos(ax), math.sin(ax)
    cyr, syr = math.cos(ay), math.sin(ay)

    def rot_v(x, y, z):
        y1 = y * cxr - z * sxr
        z1 = y * sxr + z * cxr
        x2 = x * cyr + z1 * syr
        z2 = -x * syr + z1 * cyr
        return (x2, y1, z2)

    nm["pos"] = [
        tuple(c + d for c, d in zip((cx, cy, cz), rot_v(x - cx, y - cy, z - cz)))
        for (x, y, z) in nm["pos"]
    ]
    new_vtx = []
    for vr in nm["vtx_raw"]:
        nx, ny, nz = struct.unpack_from("<3f", vr, 8)
        rnx, rny, rnz = rot_v(nx, ny, nz)
        new_vtx.append(vr[:8] + struct.pack("<3f", rnx, rny, rnz) + vr[20:])
    nm["vtx_raw"] = new_vtx
    return nm


def add_wheel_spin_frames(m: dict) -> dict:
    """
    Generate 17 extra vertex animation frames (total 18 poses, 20 deg/frame) rotating
    around the wheel's local X-axis (axle center cy, cz) — matching ACAN's chariot.brf
    for prop_instance_deform_in_cycle_loop(prop, 17, 1, duration_ms).
    """
    nm = clone_mesh(m)
    ys = [p[1] for p in nm["pos"]]
    zs = [p[2] for p in nm["pos"]]
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))

    base_normals = [struct.unpack_from("<3f", vr, 8) for vr in nm["vtx_raw"]]
    ef = bytearray()
    for ft in range(1, 18):
        theta = math.radians(20.0 * ft)
        ct = math.cos(theta)
        st = math.sin(theta)
        ef += struct.pack("<II", ft, len(nm["pos"]))
        for x, y, z in nm["pos"]:
            dy = y - cy
            dz = z - cz
            ny = cy + dy * ct - dz * st
            nz = cz + dy * st + dz * ct
            ef += struct.pack("<3f", x, ny, nz)
        ef += struct.pack("<I", len(base_normals))
        for nx, ny, nz in base_normals:
            rny = ny * ct - nz * st
            rnz = ny * st + nz * ct
            ef += struct.pack("<3f", nx, rny, rnz)
    nm["ef_cnt"] = 17
    nm["ef_bytes"] = bytes(ef)
    return nm


def translate_body_raw(brf_path: pathlib.Path, src_name: str, dst_name: str, dx: float, dy: float, dz: float):
    """Extract a collision body and translate all vertices/centers by (dx, dy, dz)."""
    buf = brf_path.read_bytes()
    pb = buf.find(b"\x04\x00\x00\x00body")
    if pb < 0:
        raise RuntimeError(f"No body section in {brf_path}")
    o = pb + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    for _ in range(cnt):
        bname, o = read_str(buf, o)
        payload_start = o
        tag, o = read_str(buf, o)
        if tag == "composite":
            nsub = struct.unpack_from("<I", buf, o)[0]
            o += 4
            is_comp = True
        else:
            nsub = 1
            o -= 4 + len(tag)
            is_comp = False
        prims_out = bytearray()
        if is_comp:
            prims_out += pack_tag("composite") + struct.pack("<I", nsub)
        pts_bounds = []
        for _s in range(nsub):
            st, o = read_str(buf, o)
            prims_out += pack_tag(st)
            if st == "manifold":
                np_ = struct.unpack_from("<I", buf, o)[0]
                o += 4
                prims_out += struct.pack("<I", np_)
                for _k in range(np_):
                    x, y, z = struct.unpack_from("<3f", buf, o)
                    o += 12
                    pts_bounds.append((x + dx, y + dy, z + dz))
                    prims_out += struct.pack("<3f", x + dx, y + dy, z + dz)
                nf = struct.unpack_from("<I", buf, o)[0]
                o += 4
                prims_out += struct.pack("<I", nf)
                for _f in range(nf):
                    prims_out += buf[o : o + 8]
                    o += 8
                    nv = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    prims_out += struct.pack("<I", nv)
                    prims_out += buf[o : o + 4 * nv]
                    o += 4 * nv
            elif st == "face":
                nv = struct.unpack_from("<I", buf, o)[0]
                o += 4
                prims_out += struct.pack("<I", nv)
                for _k in range(nv):
                    x, y, z = struct.unpack_from("<3f", buf, o)
                    o += 12
                    pts_bounds.append((x + dx, y + dy, z + dz))
                    prims_out += struct.pack("<3f", x + dx, y + dy, z + dz)
                prims_out += buf[o : o + 4]
                o += 4
            elif st == "capsule":
                r = struct.unpack_from("<f", buf, o)[0]
                p1 = struct.unpack_from("<3f", buf, o + 4)
                p2 = struct.unpack_from("<3f", buf, o + 16)
                tail = buf[o + 28 : o + 32]
                o += 32
                np1 = (p1[0] + dx, p1[1] + dy, p1[2] + dz)
                np2 = (p2[0] + dx, p2[1] + dy, p2[2] + dz)
                pts_bounds.extend([np1, np2])
                prims_out += struct.pack("<f3f3f", r, *np1, *np2) + tail
            elif st == "sphere":
                r = struct.unpack_from("<f", buf, o)[0]
                c = struct.unpack_from("<3f", buf, o + 4)
                tail = buf[o + 16 : o + 20]
                o += 20
                nc = (c[0] + dx, c[1] + dy, c[2] + dz)
                pts_bounds.append(nc)
                prims_out += struct.pack("<f3f", r, *nc) + tail
            else:
                raise ValueError(f"Unsupported body primitive {st!r} in {brf_path}")
        if bname == src_name:
            return pack_tag(dst_name) + bytes(prims_out), pts_bounds
    raise RuntimeError(f"Body {src_name!r} not found in {brf_path}")


def scale_mesh(m: dict, s: float) -> dict:
    """Uniformly scale mesh positions; unit normals stay unchanged for s > 0."""
    nm = clone_mesh(m)
    nm["pos"] = [(x * s, y * s, z * s) for (x, y, z) in nm["pos"]]
    nm["ef_cnt"] = 0
    nm["ef_bytes"] = b""
    return nm


def rotate_mesh_z180(m: dict) -> dict:
    """Rotate mesh 180 deg around Z: (x, y, z) -> (-x, -y, z) and normals too."""
    nm = clone_mesh(m)
    nm["pos"] = [(-x, -y, z) for (x, y, z) in nm["pos"]]
    nm["ef_cnt"] = 0
    nm["ef_bytes"] = b""
    new_vtx = []
    for vr in nm["vtx_raw"]:
        nx, ny, nz = struct.unpack_from("<3f", vr, 8)
        new_vtx.append(vr[:8] + struct.pack("<3f", -nx, -ny, nz) + vr[20:])
    nm["vtx_raw"] = new_vtx
    return nm


def strip_rigging(m: dict) -> dict:
    """Convert rigged mesh to static scene prop mesh while preserving vertex stride flags."""
    nm = clone_mesh(m)
    nm["bones"] = []
    return nm


def _extract_submesh(m: dict, tri_indices: list) -> dict:
    """Compact selected triangle indices into a standalone static submesh."""
    used_vi = {}
    used_pi = {}
    new_pos = []
    new_vtx = []
    new_tris = []
    for ti in tri_indices:
        a, b, c = m["tris"][ti]
        remapped = []
        for vi in (a, b, c):
            nvi = used_vi.get(vi)
            if nvi is None:
                vr = m["vtx_raw"][vi]
                pi = struct.unpack_from("<I", vr, 0)[0]
                npi = used_pi.get(pi)
                if npi is None:
                    npi = len(new_pos)
                    used_pi[pi] = npi
                    new_pos.append(m["pos"][pi])
                nvi = len(new_vtx)
                used_vi[vi] = nvi
                new_vtx.append(struct.pack("<I", npi) + vr[4:])
            remapped.append(nvi)
        new_tris.append(tuple(remapped))
    return {
        "name": m["name"],
        "flags": m["flags"],
        "mat": m["mat"],
        "pos": new_pos,
        "bones": [],
        "ef_cnt": 0,
        "ef_bytes": b"",
        "vtx_raw": new_vtx,
        "tris": new_tris,
    }


def split_mesh_by_bfs(m: dict, classify_fn):
    """
    Split a mesh into connected triangle components via BFS on shared pos indices.
    classify_fn(n_pos, (xmin,xmax), (ymin,ymax), (zmin,zmax)) returns:
      - None or "static" -> merged into static_meshes
      - ("wheel", group_id) -> grouped per group_id into wheel_meshes dict
    Returns (static_meshes_list, wheel_meshes_list).
    """
    v2p = [struct.unpack_from("<I", vr, 0)[0] for vr in m["vtx_raw"]]
    p2tris = {}
    for ti, (a, b, c) in enumerate(m["tris"]):
        for p in (v2p[a], v2p[b], v2p[c]):
            p2tris.setdefault(p, []).append(ti)
    seen = [False] * len(m["tris"])
    static_tris = []
    wheel_groups = {}
    for ti in range(len(m["tris"])):
        if seen[ti]:
            continue
        q = deque([ti])
        seen[ti] = True
        t_list = []
        p_set = set()
        while q:
            cur = q.popleft()
            t_list.append(cur)
            a, b, c = m["tris"][cur]
            for p in (v2p[a], v2p[b], v2p[c]):
                p_set.add(p)
                for nt in p2tris[p]:
                    if not seen[nt]:
                        seen[nt] = True
                        q.append(nt)
        xs = [m["pos"][p][0] for p in p_set]
        ys = [m["pos"][p][1] for p in p_set]
        zs = [m["pos"][p][2] for p in p_set]
        key = classify_fn(len(p_set), (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
        if key is None or key == "static":
            static_tris.extend(t_list)
        elif isinstance(key, tuple) and key[0] == "wheel":
            wheel_groups.setdefault(key[1], []).extend(t_list)
        else:
            raise ValueError(f"Unknown BFS classification key: {key!r}")
    static_list = [_extract_submesh(m, static_tris)] if static_tris else []
    wheel_list = [_extract_submesh(m, wheel_groups[k]) for k in sorted(wheel_groups, key=str)]
    return static_list, wheel_list


def make_micro_engine_horse(name: str, mat: str) -> dict:
    """1-millimeter rigged micro-triangle on bone 0 of skel_horse (zero shadow, full capsule)."""
    return {
        "name": name,
        "flags": 0,
        "mat": mat,
        "pos": [(0.0, 0.0, 0.20), (0.001, 0.0, 0.20), (0.0, 0.001, 0.20)],
        "bones": [(0, [(0, 1.0), (1, 1.0), (2, 1.0)])],
        "ef_cnt": 0,
        "ef_bytes": b"",
        "vtx_raw": [
            struct.pack("<II3f4f", i, 0xFFFFFFFF, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0)
            for i in range(3)
        ],
        "tris": [(0, 1, 2)],
    }


def make_box_body_raw(body_name: str, boxes: list):
    """Build single or composite outward-CCW manifold box collision body."""
    assert boxes, f"Empty box list for {body_name}"
    out = bytearray()
    if len(boxes) > 1:
        out += pack_tag("composite") + struct.pack("<I", len(boxes))
    quads = [
        (0, 1, 5, 4),  # -Y
        (2, 3, 7, 6),  # +Y
        (3, 0, 4, 7),  # -X
        (1, 2, 6, 5),  # +X
        (3, 2, 1, 0),  # -Z
        (4, 5, 6, 7),  # +Z
    ]
    all_pts = []
    for (x0, x1, y0, y1, z0, z1) in boxes:
        assert x0 < x1 and y0 < y1 and z0 < z1, f"Bad box in {body_name}: {(x0,x1,y0,y1,z0,z1)}"
        pts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        all_pts.extend(pts)
        out += pack_tag("manifold") + struct.pack("<I", len(pts))
        for p in pts:
            out += struct.pack("<3f", *p)
        out += struct.pack("<I", len(quads))
        for q in quads:
            out += struct.pack("<iiI4i", -1, 0, 4, *q)
    return pack_tag(body_name) + bytes(out), all_pts


def quat_normalize(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w)
    if n < 1e-12:
        return (0.0, 0.0, 0.0, 1.0)
    return (x / n, y / n, z / n, w / n)


def quat_mul(q1, q2):
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return quat_normalize((
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
    ))


def quat_axis_angle(ax: float, ay: float, az: float, deg: float):
    half = math.radians(deg) * 0.5
    s = math.sin(half)
    return quat_normalize((ax * s, ay * s, az * s, math.cos(half)))


def quat_slerp(q1, q2, t: float):
    q1 = quat_normalize(q1)
    q2 = quat_normalize(q2)
    dot = q1[0] * q2[0] + q1[1] * q2[1] + q1[2] * q2[2] + q1[3] * q2[3]
    if dot < 0.0:
        q2 = (-q2[0], -q2[1], -q2[2], -q2[3])
        dot = -dot
    if dot > 0.9995:
        return quat_normalize((
            q1[0] + t * (q2[0] - q1[0]),
            q1[1] + t * (q2[1] - q1[1]),
            q1[2] + t * (q2[2] - q1[2]),
            q1[3] + t * (q2[3] - q1[3]),
        ))
    theta_0 = math.acos(max(-1.0, min(1.0, dot)))
    theta = theta_0 * t
    sin_theta = math.sin(theta)
    sin_theta_0 = math.sin(theta_0)
    s0 = math.cos(theta) - dot * sin_theta / sin_theta_0
    s1 = sin_theta / sin_theta_0
    return quat_normalize((
        s0 * q1[0] + s1 * q2[0],
        s0 * q1[1] + s1 * q2[1],
        s0 * q1[2] + s1 * q2[2],
        s0 * q1[3] + s1 * q2[3],
    ))


def unpack_skel_anim(raw: bytes) -> dict:
    o = 0
    name, o = read_str(raw, o)
    bc = struct.unpack_from("<I", raw, o)[0]
    o += 4
    bones = []
    for _ in range(bc):
        fc = struct.unpack_from("<I", raw, o)[0]
        o += 4
        keys = [struct.unpack_from("<i4f", raw, o + 20 * i) for i in range(fc)]
        o += 20 * fc
        bones.append(keys)
    rfc = struct.unpack_from("<I", raw, o)[0]
    o += 4
    roots = [struct.unpack_from("<i3f", raw, o + 16 * i) for i in range(rfc)]
    o += 16 * rfc
    assert o == len(raw), f"Trailing anim bytes in {name}: {o} != {len(raw)}"
    return {"name": name, "bones": bones, "roots": roots}


def pack_skel_anim(name: str, bones: list, roots: list) -> bytes:
    out = bytearray()
    out += pack_tag(name) + struct.pack("<I", len(bones))
    for keys in bones:
        out += struct.pack("<I", len(keys))
        for f, qx, qy, qz, qw in keys:
            out += struct.pack("<i4f", int(f), float(qx), float(qy), float(qz), float(qw))
    out += struct.pack("<I", len(roots))
    for f, tx, ty, tz in roots:
        out += struct.pack("<i3f", int(f), float(tx), float(ty), float(tz))
    return bytes(out)


def sample_bone_quat(keys: list, frame: float):
    if not keys:
        return (0.0, 0.0, 0.0, 1.0)
    if frame <= keys[0][0]:
        return keys[0][1:5]
    if frame >= keys[-1][0]:
        return keys[-1][1:5]
    for i in range(len(keys) - 1):
        f0 = keys[i][0]
        f1 = keys[i + 1][0]
        if f0 <= frame <= f1:
            if f1 == f0:
                return keys[i][1:5]
            u = (frame - f0) / float(f1 - f0)
            return quat_slerp(keys[i][1:5], keys[i + 1][1:5], u)
    return keys[-1][1:5]


def extract_skeleton_anims(src_brf: pathlib.Path, target_names):
    """Multi-section BRF scanner for skeleton_anim entries."""
    buf = src_brf.read_bytes()
    o = 0
    wanted = set(target_names)
    found = {}
    while o < len(buf):
        sec, o = read_str(buf, o)
        if sec == "end":
            break
        if sec == "rfver ":
            o += 4
            continue
        cnt = struct.unpack_from("<I", buf, o)[0]
        o += 4
        if sec == "skeleton_anim":
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                bc = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _ in range(bc):
                    fc = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 20 * fc
                rfc = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 16 * rfc
                if name in wanted:
                    found[name] = buf[st:o]
        elif sec == "mesh":
            for _ in range(cnt):
                _, o = read_str(buf, o)
                mf = struct.unpack_from("<I", buf, o)[0]
                o += 4
                _, o = read_str(buf, o)
                pc = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * pc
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
                wb = bool(mf & 0x20000)
                tan = bool(mf & 0x10000)
                o += ((28 + (13 if tan else 0)) if wb else 36) * vc
                tc = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * tc
        elif sec == "texture":
            for _ in range(cnt):
                _, o = read_str(buf, o)
                o += 4
        elif sec == "material":
            for _ in range(cnt):
                _, o = read_str(buf, o)
                o += 4
                _, o = read_str(buf, o)
                for _k in range(5):
                    _, o = read_str(buf, o)
                o += 16
        elif sec == "body":
            for _ in range(cnt):
                _, o = read_str(buf, o)
                tag, o = read_str(buf, o)
                if tag == "composite":
                    nsub = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                else:
                    nsub = 1
                    o -= 4 + len(tag)
                for _s in range(nsub):
                    st_tag, o = read_str(buf, o)
                    if st_tag == "manifold":
                        np_ = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * np_
                        nf = struct.unpack_from("<I", buf, o)[0]
                        o += 4
                        for _f in range(nf):
                            o += 8
                            nv = struct.unpack_from("<I", buf, o)[0]
                            o += 4 + 4 * nv
                    elif st_tag == "face":
                        nv = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * nv + 4
                    elif st_tag == "capsule":
                        o += 32
                    elif st_tag == "sphere":
                        o += 20
                    else:
                        raise ValueError(f"Unsupported body primitive {st_tag!r} in {src_brf}")
        elif sec == "skeleton":
            for _ in range(cnt):
                _, o = read_str(buf, o)
                bc = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _b in range(bc):
                    o += 4 + 4 * 12  # parent + 4 vec3
                    _, o = read_str(buf, o)
        else:
            break
    missing = wanted - set(found)
    if missing:
        raise RuntimeError(f"Missing skeleton_anim entries {missing} in {src_brf}")
    return [found[n] for n in target_names]


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def mat3_mul(A, B):
    out = [0.0] * 9
    for col in range(3):
        bx, by, bz = B[col * 3], B[col * 3 + 1], B[col * 3 + 2]
        for row in range(3):
            out[col * 3 + row] = A[row] * bx + A[3 + row] * by + A[6 + row] * bz
    return tuple(out)


def mat3_vec(A, v):
    return (
        A[0] * v[0] + A[3] * v[1] + A[6] * v[2],
        A[1] * v[0] + A[4] * v[1] + A[7] * v[2],
        A[2] * v[0] + A[5] * v[1] + A[8] * v[2],
    )


def quat_to_mat3(q):
    x, y, z, w = quat_normalize(q)
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return (
        1.0 - 2.0 * (yy + zz), 2.0 * (xy + wz),       2.0 * (xz - wy),
        2.0 * (xy - wz),       1.0 - 2.0 * (xx + zz), 2.0 * (yz + wx),
        2.0 * (xz + wy),       2.0 * (yz - wx),       1.0 - 2.0 * (xx + yy),
    )


def sample_root_key(roots: list, frame: float):
    if not roots:
        return (0.0, 0.0, 0.0)
    if frame <= roots[0][0]:
        return roots[0][1:4]
    if frame >= roots[-1][0]:
        return roots[-1][1:4]
    for i in range(len(roots) - 1):
        f0 = roots[i][0]
        f1 = roots[i + 1][0]
        if f0 <= frame <= f1:
            if f1 == f0:
                return roots[i][1:4]
            u = (frame - f0) / float(f1 - f0)
            return tuple(roots[i][1 + k] + u * (roots[i + 1][1 + k] - roots[i][1 + k]) for k in range(3))
    return roots[-1][1:4]


def parse_warband_skeleton(brf_path: pathlib.Path, target_name: str) -> list:
    """Parse a Warband skeleton record (parent, name, flags, 12f column-major matrix)."""
    buf = brf_path.read_bytes()
    o = 0
    while o < len(buf):
        sec, o = read_str(buf, o)
        if sec == "end":
            break
        if sec == "rfver ":
            o += 4
            continue
        cnt = struct.unpack_from("<I", buf, o)[0]
        o += 4
        if sec == "skeleton":
            for _ in range(cnt):
                sname, o = read_str(buf, o)
                bc = struct.unpack_from("<I", buf, o)[0]
                o += 4
                bones = []
                for _b in range(bc):
                    parent = struct.unpack_from("<i", buf, o)[0]
                    o += 4
                    bname, o = read_str(buf, o)
                    bflags = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    mat12 = struct.unpack_from("<12f", buf, o)
                    o += 48
                    bones.append({"parent": parent, "name": bname, "flags": bflags, "mat": mat12})
                if sname == target_name:
                    return bones
        else:
            raise RuntimeError(f"Unexpected section {sec!r} before skeleton in {brf_path}")
    raise RuntimeError(f"Skeleton {target_name!r} not found in {brf_path}")


def bake_vertex_animated_lead_horse(
    src_mesh: dict,
    skel_horse: list,
    anim_horse: dict,
    dx: float,
    dy: float,
    dz: float,
    phase_offset: int = 0,
) -> dict:
    """
    Evaluate 28-bone skel_horse FK + LBS at origin (0,0,0) FIRST (eliminating lever-arm
    pretzel distortion), then translate by (dx, dy, dz) and strip rigging (bones=[]).
      Base frame 0: anim_horse standing frame 600
      Extra frames 1..17: anim_horse gallop cycle 100..116 (17 seamless phases)
    """
    g_rot, g_pos = [], []
    for b in skel_horse:
        R, t, par = b["mat"][:9], b["mat"][9:12], b["parent"]
        if par < 0:
            g_rot.append(R)
            g_pos.append(t)
        else:
            rt = mat3_vec(g_rot[par], t)
            g_pos.append((g_pos[par][0] + rt[0], g_pos[par][1] + rt[1], g_pos[par][2] + rt[2]))
            g_rot.append(mat3_mul(g_rot[par], R))

    weights = [[] for _ in range(len(src_mesh["pos"]))]
    for bid, entries in src_mesh["bones"]:
        for vi, w in entries:
            weights[vi].append((bid, w))

    # Build per-vertex bone weights from vtx_raw (for normal skinning)
    v2p = [struct.unpack_from("<I", vr, 0)[0] for vr in src_mesh["vtx_raw"]]
    base_normals = [struct.unpack_from("<3f", vr, 8) for vr in src_mesh["vtx_raw"]]

    def eval_frame(frame: float):
        rk = sample_root_key(anim_horse["roots"], frame)
        arot, apos = [], []
        for i, b in enumerate(skel_horse):
            t, par = b["mat"][9:12], b["parent"]
            Q = quat_to_mat3(sample_bone_quat(anim_horse["bones"][i], frame))
            if par < 0:
                arot.append(Q)
                apos.append((t[0] + rk[0], t[1] + rk[1], t[2] + rk[2]))
            else:
                rt = mat3_vec(arot[par], t)
                apos.append((apos[par][0] + rt[0], apos[par][1] + rt[1], apos[par][2] + rt[2]))
                arot.append(mat3_mul(arot[par], Q))

        out_pos = []
        for vi, v in enumerate(src_mesh["pos"]):
            ws = weights[vi]
            if not ws:
                out_pos.append((v[0] + dx, v[1] + dy, v[2] + dz))
                continue
            acc_x = acc_y = acc_z = 0.0
            wsum = sum(w for _, w in ws) or 1.0
            for bid, w in ws:
                Rb, pb = g_rot[bid], g_pos[bid]
                vx, vy, vz = v[0] - pb[0], v[1] - pb[1], v[2] - pb[2]
                lx = Rb[0] * vx + Rb[1] * vy + Rb[2] * vz
                ly = Rb[3] * vx + Rb[4] * vy + Rb[5] * vz
                lz = Rb[6] * vx + Rb[7] * vy + Rb[8] * vz
                av = mat3_vec(arot[bid], (lx, ly, lz))
                fw = w / wsum
                acc_x += fw * (apos[bid][0] + av[0])
                acc_y += fw * (apos[bid][1] + av[1])
                acc_z += fw * (apos[bid][2] + av[2])
            out_pos.append((acc_x + dx, acc_y + dy, acc_z + dz))

        out_nrm = []
        for vi, (nx, ny, nz) in enumerate(base_normals):
            ws = weights[v2p[vi]]
            if not ws:
                out_nrm.append((nx, ny, nz))
                continue
            ax = ay = az = 0.0
            wsum = sum(w for _, w in ws) or 1.0
            for bid, w in ws:
                Rb = g_rot[bid]
                lx = Rb[0] * nx + Rb[1] * ny + Rb[2] * nz
                ly = Rb[3] * nx + Rb[4] * ny + Rb[5] * nz
                lz = Rb[6] * nx + Rb[7] * ny + Rb[8] * nz
                an = mat3_vec(arot[bid], (lx, ly, lz))
                fw = w / wsum
                ax += fw * an[0]
                ay += fw * an[1]
                az += fw * an[2]
            ln = math.sqrt(ax * ax + ay * ay + az * az)
            if ln > 1e-8:
                out_nrm.append((ax / ln, ay / ln, az / ln))
            else:
                out_nrm.append((nx, ny, nz))
        return out_pos, out_nrm

    nm = clone_mesh(src_mesh)
    nm["bones"] = []
    pos0, nrm0 = eval_frame(600.0)
    nm["pos"] = pos0
    nm["vtx_raw"] = [
        vr[:8] + struct.pack("<3f", *nrm0[vi]) + vr[20:]
        for vi, vr in enumerate(nm["vtx_raw"])
    ]
    ef = bytearray()
    for ft in range(1, 18):
        step = (ft - 1 + phase_offset) % 17
        frame = 100.0 + (16.0 * step / 17.0)
        pf, nf = eval_frame(frame)
        ef += struct.pack("<II", ft, len(pf))
        for p in pf:
            ef += struct.pack("<3f", *p)
        ef += struct.pack("<I", len(nf))
        for n in nf:
            ef += struct.pack("<3f", *n)
    nm["ef_cnt"] = 17
    nm["ef_bytes"] = bytes(ef)
    return nm


def build_vehicle_anims(anim_horse: dict) -> list:
    """Build 15 animations (13 20-bone human + 2 28-bone skel_horse engine vibration)."""
    raw_chariot, raw_cheer = extract_skeleton_anims(
        ACAN_DIR / "Resource" / "animations.brf",
        ["chariot_1", "animation_circus_1"],
    )
    chariot_1 = unpack_skel_anim(raw_chariot)
    sit_idle = unpack_skel_anim(
        extract_skeleton_anims(BW_DIR / "Resource" / "a.animations.brf", ["zzzz.Anim_SittingIdleTrain"])[0]
    )
    sit_relax = unpack_skel_anim(
        extract_skeleton_anims(BW_DIR / "Resource" / "a.animations.brf", ["zzzz.Anim_SittingRelaxed"])[0]
    )
    sit_cross = unpack_skel_anim(
        extract_skeleton_anims(BW_DIR / "Resource" / "a.animations.brf", ["zzz.ani_sitting_cross_legged"])[0]
    )
    ctrl_carriage = unpack_skel_anim(
        extract_skeleton_anims(COMMON_RES / "xiaoxuan_ani_chinese_style.brf", ["Control carriage"])[0]
    )
    dzb_driver = unpack_skel_anim(
        extract_skeleton_anims(DZB_DIR / "Resource" / "vehicles.brf", ["driver"])[0]
    )
    dp_bus_drv = unpack_skel_anim(
        extract_skeleton_anims(DP09_DIR / "Resource" / "animations_new.brf", ["bus_driving"])[0]
    )
    dp_car_stand = unpack_skel_anim(
        extract_skeleton_anims(DP09_DIR / "Resource" / "animations_new.brf", ["car_anim_stand"])[0]
    )
    bor_sit_cheer = unpack_skel_anim(
        extract_skeleton_anims(BOR_DIR / "Resource" / "ani_speclife.brf", ["arena_sit_cheer_a"])[0]
    )
    dag_ride1 = unpack_skel_anim(
        extract_skeleton_anims(DAG_DIR / "Resource" / "animaciones.brf", ["ride_1"])[0]
    )

    assert len(sit_cross["bones"]) == 20, "sit_cross bone count != 20"
    assert len(dp_bus_drv["bones"]) == 20, "bus_driving bone count != 20"
    assert len(dp_car_stand["bones"]) == 20, "car_anim_stand bone count != 20"
    assert len(bor_sit_cheer["bones"]) == 20, "arena_sit_cheer_a bone count != 20"
    assert len(dag_ride1["bones"]) == 20, "ride_1 bone count != 20"

    # 3. chu_chariot_1 (21 frames: boots planted on +0.953m Chu basket floor behind -1.86m rail)
    chu_bones = [[(f, *sample_bone_quat(chariot_1["bones"][b], f)) for f in range(21)] for b in range(20)]
    chu_roots = [(f, 0.0, -2.55, 0.90) for f in range(21)]
    raw_chu_chariot = pack_skel_anim("chu_chariot_1", chu_bones, chu_roots)

    # 4. stagecoach_driver_sit (40 frames: elevated +2.44m 1866 stagecoach bench at Y_w=-2.36m)
    sd_bones = []
    for b in range(20):
        src = sit_idle["bones"][b] if b <= 9 else ctrl_carriage["bones"][b]
        sd_bones.append([(f, *sample_bone_quat(src, f)) for f in range(40)])
    sd_roots = [(f, 0.0, -2.36, 1.54) for f in range(40)]
    raw_stagecoach_driver = pack_skel_anim("stagecoach_driver_sit", sd_bones, sd_roots)

    # 5. wagon_driver_sit (40 frames: +1.49..1.50m bench on prisoner/covered/supply wagons at Y_w=-2.50m)
    wd_bones = []
    for b in range(20):
        src = sit_idle["bones"][b] if b <= 9 else ctrl_carriage["bones"][b]
        wd_bones.append([(f, *sample_bone_quat(src, f)) for f in range(40)])
    wd_roots = [(f, 0.0, -2.50, 0.59) for f in range(40)]
    raw_wagon_driver = pack_skel_anim("wagon_driver_sit", wd_bones, wd_roots)

    # 6. bike_rider_pose (16 frames from Daggerfall ride_1: dynamic biker crouch & handlebar grip)
    br_bones = [[(f, *sample_bone_quat(dag_ride1["bones"][b], f)) for f in range(16)] for b in range(20)]
    br_roots = [(f, 0.0, -0.72, -0.02) for f in range(16)]
    raw_bike_rider = pack_skel_anim("bike_rider_pose", br_bones, br_roots)

    # 7. car_enter_left_anim (26 frames 0..25: standing -> stoop/step across sill -> left driver seat)
    ce_bones = [[] for _ in range(20)]
    ce_roots = []
    p0 = (-1.22, -0.65, -0.02)
    p1 = (-0.84, -0.65, -0.06)
    p2 = (-0.46, -0.65, -0.04)
    for f in range(26):
        stoop = math.sin(math.pi * f / 25.0) * 20.0
        q_stoop = quat_axis_angle(1.0, 0.0, 0.0, stoop)
        for b in range(20):
            qa0 = sample_bone_quat(sit_relax["bones"][b], 0)
            qa10 = sample_bone_quat(sit_relax["bones"][b], 10)
            qb0 = sample_bone_quat(dzb_driver["bones"][b], 0)
            if f <= 12:
                q = quat_slerp(qa0, qa10, f / 12.0)
            else:
                q = quat_slerp(qa10, qb0, (f - 12) / 13.0)
            if b in (8, 9):
                q = quat_mul(q, q_stoop)
            ce_bones[b].append((f, *q))
        if f <= 12:
            u = smoothstep(f / 12.0)
            tx = p0[0] + u * (p1[0] - p0[0])
            ty = p0[1] + u * (p1[1] - p0[1])
            tz = p0[2] + u * (p1[2] - p0[2])
        else:
            u = smoothstep((f - 12) / 13.0)
            tx = p1[0] + u * (p2[0] - p1[0])
            ty = p1[1] + u * (p2[1] - p1[1])
            tz = p1[2] + u * (p2[2] - p1[2])
        ce_roots.append((f, tx, ty, tz))
    raw_car_enter = pack_skel_anim("car_enter_left_anim", ce_bones, ce_roots)

    # 8. car_driver_left_anim (20 frames: retargeted steering wheel pose at GTO left bucket seat)
    cd_bones = [[(f, *sample_bone_quat(dzb_driver["bones"][b], f)) for f in range(20)] for b in range(20)]
    cd_roots = [(f, -0.46, -0.65, -0.04) for f in range(20)]
    raw_car_driver = pack_skel_anim("car_driver_left_anim", cd_bones, cd_roots)

    # 9. truck_apc_driver_anim (20 frames from Das Parabellum bus_driving, upright cab steering)
    ta_bones = [[(f, *sample_bone_quat(dp_bus_drv["bones"][b], f)) for f in range(20)] for b in range(20)]
    ta_roots = [(f, -0.46, -0.72, 0.12) for f in range(20)]
    raw_truck_apc_driver = pack_skel_anim("truck_apc_driver_anim", ta_bones, ta_roots)

    # 10. car_passenger_sit_anim (40 frames: zero-centered sitting pose for chair co-passengers)
    cp_bones = [[(f, *sample_bone_quat(sit_idle["bones"][b], f)) for f in range(40)] for b in range(20)]
    cp_roots = [(f, 0.00, 0.00, -0.42) for f in range(40)]
    raw_car_pax = pack_skel_anim("car_passenger_sit_anim", cp_bones, cp_roots)

    # 11. veh_deck_stand_anim (12 frames from Das Parabellum car_anim_stand: flexed-knee braced stance)
    ds_bones = [[(f, *sample_bone_quat(dp_car_stand["bones"][b], f)) for f in range(12)] for b in range(20)]
    ds_roots = [(f, 0.00, 0.00, -0.05) for f in range(12)]
    raw_deck_stand = pack_skel_anim("veh_deck_stand_anim", ds_bones, ds_roots)

    # 12. pax_sit_cross_anim (39 frames from Barbed Wire zzz.ani_sitting_cross_legged: flatbed decks)
    sc_bones = [[(f, *sample_bone_quat(sit_cross["bones"][b], f)) for f in range(39)] for b in range(20)]
    sc_roots = [(f, 0.00, 0.00, -0.88) for f in range(39)]
    raw_sit_cross = pack_skel_anim("pax_sit_cross_anim", sc_bones, sc_roots)

    # 13. arena_sit_cheer_anim (105 frames from Bones of Ragnvald arena_sit_cheer_a: grandstand crowd)
    ac_bones = [[(f, *sample_bone_quat(bor_sit_cheer["bones"][b], f)) for f in range(105)] for b in range(20)]
    ac_roots = [(f, 0.00, 0.00, -0.44) for f in range(105)]
    raw_arena_sit_cheer = pack_skel_anim("arena_sit_cheer_anim", ac_bones, ac_roots)

    # 14. modern_engine_idle (20 frames, 28-bone skel_horse: level pose + ±4mm crisp idle purr)
    h_num_bones = len(anim_horse["bones"])
    assert h_num_bones == 28, f"Expected 28 skel_horse bones, got {h_num_bones}"
    mi_bones = []
    for b in range(h_num_bones):
        if b == 0:
            mi_bones.append([(f, 0.0, 0.0, 0.0, 1.0) for f in range(20)])
        else:
            qb = sample_bone_quat(anim_horse["bones"][b], 600.0)
            mi_bones.append([(f, *qb) for f in range(20)])
    mi_roots = [(f, 0.0, -0.096, 0.0026 + (0.004 if f % 2 == 0 else -0.004)) for f in range(20)]
    raw_modern_idle = pack_skel_anim("modern_engine_idle", mi_bones, mi_roots)

    # 15. modern_engine_drive (20 frames, 28-bone skel_horse: level + ±0.28° micro-chatter + ±1.8cm high-freq vertical vib)
    vib_pattern = [0.016, -0.015, 0.019, -0.017, 0.014, -0.018, 0.017, -0.014, 0.018, -0.016]
    md_bones = []
    for b in range(h_num_bones):
        if b == 0:
            md_bones.append([
                (f, *quat_axis_angle(1.0, 0.0, 0.0, 0.28 if f % 2 == 0 else -0.24))
                for f in range(20)
            ])
        else:
            qb = sample_bone_quat(anim_horse["bones"][b], 600.0)
            md_bones.append([(f, *qb) for f in range(20)])
    md_roots = [(f, 0.0, -0.096, 0.0026 + vib_pattern[f % 10]) for f in range(20)]
    raw_modern_drive = pack_skel_anim("modern_engine_drive", md_bones, md_roots)

    return [
        raw_chariot,
        raw_cheer,
        raw_chu_chariot,
        raw_stagecoach_driver,
        raw_wagon_driver,
        raw_bike_rider,
        raw_car_enter,
        raw_car_driver,
        raw_truck_apc_driver,
        raw_car_pax,
        raw_deck_stand,
        raw_sit_cross,
        raw_arena_sit_cheer,
        raw_modern_idle,
        raw_modern_drive,
    ]


# ---------------------------------------------------------------------------
# Sound copying
# ---------------------------------------------------------------------------

def copy_sounds():
    OUT_SND.mkdir(parents=True, exist_ok=True)
    copies = [
        (ACAN_DIR / "Sounds" / "chariot_1.wav", "chariot_1.wav"),
        (ACAN_DIR / "Sounds" / "chariot_2.wav", "chariot_2.wav"),
        (IMP_DIR / "Sounds" / "Chariot_FS_Walk_Blade_01b.ogg", "chariot_blade_1.ogg"),
        (IMP_DIR / "Sounds" / "Chariot_FS_Walk_Blade_02b.ogg", "chariot_blade_2.ogg"),
        (IMP_DIR / "Sounds" / "CARTHAGEHORN2.ogg", "chariot_warhorn.ogg"),
        (WD_DIR / "Sounds" / "whip.ogg", "chariot_whip.ogg"),
        (WD_DIR / "Sounds" / "start_race.ogg", "chariot_race_start.ogg"),
        (WD_DIR / "Sounds" / "grind_1.ogg", "chariot_grind_1.ogg"),
        (WD_DIR / "Sounds" / "grind_2.ogg", "chariot_grind_2.ogg"),
        (WD_DIR / "Sounds" / "grind_3.ogg", "chariot_grind_3.ogg"),
        (WD_DIR / "Sounds" / "grind_4.ogg", "chariot_grind_4.ogg"),
        (WD_DIR / "Sounds" / "grind_5.ogg", "chariot_grind_5.ogg"),
        (WD_DIR / "Sounds" / "ram_1.ogg", "chariot_crash_1.ogg"),
        (WD_DIR / "Sounds" / "ram_2.ogg", "chariot_crash_2.ogg"),
        (PARA_DIR / "Sounds" / "bike_engine.wav", "veh_bike_loop.wav"),
        (DZB_DIR / "Sounds" / "car_loop.ogg", "veh_car_loop.ogg"),
        (DZB_DIR / "Sounds" / "Tankmov.ogg", "veh_apc_loop.ogg"),
        (PARA_DIR / "Sounds" / "btlfld1_tank_destruction1.wav", "veh_explosion.wav"),
    ]
    for src, dst_name in copies:
        assert src.is_file(), f"Missing source sound: {src}"
        shutil.copy2(src, OUT_SND / dst_name)
    print(f"[Sounds] Copied {len(copies)} sound files to {OUT_SND}")


# ---------------------------------------------------------------------------
# Shader sanitization (strict Linux OpenGL skin vs static + tangent-safe)
# ---------------------------------------------------------------------------

def sanitize_shader_for_usage(
    is_skinned: bool,
    has_tan: bool,
    orig_flags: int,
    orig_shader: str,
    orig_mat: str,
    has_bump: bool,
    has_spec: bool,
) -> tuple:
    """Return (shader_name, use_bump, extra_flags)."""
    effective_bump = has_bump and has_tan
    if is_skinned:
        if effective_bump and has_spec:
            return ("specular_shader_skin_bump_high", True, 0)
        if effective_bump:
            return ("nospecular_shader_skin_bump_high_aniso", True, 0)
        return ("standart_shader_skin_nobump_nospec", False, 0)
    # Non-rigged static / vertex-animated mesh (bc == 0)
    ml = orig_mat.lower()
    sl = (orig_shader or "").lower()
    if "glass" in ml:
        return ("tex_mul_color_alpha", False, 0x104)
    if "alpha" in sl:
        return ("tex_mul_color_alpha", False, 0)
    if effective_bump and has_spec:
        return ("specular_shader_noskin_bump_high", True, 0)
    if effective_bump:
        return ("standart_shader_bump_nospec_high_noterraincolor", True, 0)
    if (orig_flags & 0x0F00) != 0 and (orig_flags & 0x300) != 0:
        return ("simple_shader", False, 0)
    return ("standart_shader_nobump_nospec", False, 0)


def sanitize_mat_flags(is_skinned: bool, orig_flags: int, extra_fl: int) -> int:
    """Strip static-batching / LOD / tableau upper bits (0x40000 | 0x80000+) that cause 0xe2c2ed segfault."""
    if is_skinned:
        return (orig_flags & 0x3FFF) | 0x720 | extra_fl
    return (orig_flags & 0xFFFF) | extra_fl


def sanitize_tex_stem(mod_tag: str, raw_stem: str) -> str:
    clean = raw_stem.strip()
    if clean.lower().endswith(".dds"):
        clean = clean[:-4]
    clean = clean.lower().replace(" ", "_")
    return f"chr_{mod_tag}_{clean}"


def build_assets():
    OUT_RES.mkdir(parents=True, exist_ok=True)
    OUT_TEX.mkdir(parents=True, exist_ok=True)

    # 1. Sounds
    copy_sounds()

    # Load skel_horse + anim_horse once (used for modern engine anims & LBS lead horses)
    skel_horse = parse_warband_skeleton(COMMON_RES / "horse_skeleton.brf", "skel_horse")
    anim_horse = unpack_skel_anim(
        extract_skeleton_anims(COMMON_RES / "ani_horse_mounted.brf", ["anim_horse"])[0]
    )

    # 2. Animations BRF (15 animations: 13 human + 2 skel_horse high-freq engine vibration)
    anim_recs = build_vehicle_anims(anim_horse)
    anim_brf = OUT_RES / "chariot_pack_anim.brf"
    write_brf(anim_brf, [("skeleton_anim", anim_recs)])
    print(f"[Anim BRF] Wrote {anim_brf.name} ({len(anim_recs)} animations, {anim_brf.stat().st_size} B)")

    # 3. Parse CommonRes materials + source mod materials
    common_mats = itn.parse_all_materials([COMMON_RES])
    mod_meta = {
        "acan":  {"mats": itn.parse_all_materials([ACAN_DIR / "Resource", COMMON_RES]),  "tex_dirs": [ACAN_DIR / "Textures", WB_TEX]},
        "imp":   {"mats": itn.parse_all_materials([IMP_DIR / "Resource", COMMON_RES]),   "tex_dirs": [IMP_DIR / "Textures", WB_TEX]},
        "pf":    {"mats": itn.parse_all_materials([PF_DIR / "Resource", COMMON_RES]),    "tex_dirs": [PF_DIR / "Textures", WB_TEX]},
        "wd":    {"mats": itn.parse_all_materials([WD_DIR / "Resource", COMMON_RES]),    "tex_dirs": [WD_DIR / "Textures", WB_TEX]},
        "csk":   {"mats": itn.parse_all_materials([CSK_DIR / "Resource", COMMON_RES]),   "tex_dirs": [CSK_DIR / "Textures", WB_TEX]},
        "w1866": {"mats": itn.parse_all_materials([W1866_DIR / "Resource", COMMON_RES]), "tex_dirs": [W1866_DIR / "Textures", WB_TEX]},
        "acwr":  {"mats": itn.parse_all_materials([ACWR_DIR / "Resource", COMMON_RES]),  "tex_dirs": [ACWR_DIR / "Textures", WB_TEX]},
        "dzb":   {"mats": itn.parse_all_materials([DZB_DIR / "Resource", COMMON_RES]),   "tex_dirs": [DZB_DIR / "Textures", WB_TEX]},
    }

    # Parse source BRFs once
    acan_chariot = parse_all_meshes_in_brf(ACAN_DIR / "Resource" / "chariot.brf")
    acan_nomads = parse_all_meshes_in_brf(ACAN_DIR / "Resource" / "sceneprops_nomads.brf")
    acan_rb1 = parse_all_meshes_in_brf(ACAN_DIR / "Resource" / "roman_buildings.brf")
    acan_rb2 = parse_all_meshes_in_brf(ACAN_DIR / "Resource" / "roman_buildings_2.brf")
    acan_rbg = parse_all_meshes_in_brf(ACAN_DIR / "Resource" / "roman_buildings_greek.brf")

    imp_horse = parse_all_meshes_in_brf(IMP_DIR / "Resource" / "horse.brf")
    imp_icons = parse_all_meshes_in_brf(IMP_DIR / "Resource" / "icon_item.brf")

    pf_carts = parse_all_meshes_in_brf(PF_DIR / "Resource" / "pw_carts.brf")
    pf_ferry = parse_all_meshes_in_brf(PF_DIR / "Resource" / "pw_ferry_boat.brf")

    wd_wakka = parse_all_meshes_in_brf(WD_DIR / "Resource" / "wakka.brf")
    wd_horse = parse_all_meshes_in_brf(WD_DIR / "Resource" / "bw_horse_meshes.brf")
    wd_art = parse_all_meshes_in_brf(WD_DIR / "Resource" / "art.brf")

    csk_zhanche = parse_all_meshes_in_brf(CSK_DIR / "Resource" / "zanguo_zhanche.brf")
    w1866_props = parse_all_meshes_in_brf(W1866_DIR / "Resource" / "1866_scene_props.brf")
    acwr_sp4 = parse_all_meshes_in_brf(ACWR_DIR / "Resource" / "scene_props4.brf")
    acwr_misce = parse_all_meshes_in_brf(ACWR_DIR / "Resource" / "misc_e.brf")
    dzb_harleys = parse_all_meshes_in_brf(DZB_DIR / "Resource" / "harleys.brf")
    dzb_newrides = parse_all_meshes_in_brf(DZB_DIR / "Resource" / "newrides.brf")
    dzb_veh1 = parse_all_meshes_in_brf(DZB_DIR / "Resource" / "vehicles.brf")
    dzb_veh2 = parse_all_meshes_in_brf(DZB_DIR / "Resource" / "vehicles2.brf")

    # Collect (mod_tag, mesh_dict) entries before material remapping
    geo_entries = []  # list of (mod_tag, mesh_dict)

    def add_tagged_group(target_base: str, tagged_meshes: list):
        assert tagged_meshes, f"Empty mesh group {target_base}"
        for idx, (mtag, m) in enumerate(tagged_meshes):
            nm = clone_mesh(m)
            nm["name"] = target_base if (len(tagged_meshes) == 1 and idx == 0) else f"{target_base}.{idx}"
            geo_entries.append((mtag, nm))

    def add_group(mod_tag: str, target_base: str, meshes: list):
        add_tagged_group(target_base, [(mod_tag, m) for m in meshes])

    def copy_from(mod_tag: str, cat: dict, src_base: str, dst_base: str):
        assert src_base in cat, f"Missing mesh {src_base!r} for {mod_tag}"
        add_group(mod_tag, dst_base, cat[src_base])

    # ---- A. ACAN Chariots & Draft Teams ----
    for src, dst in [
        ("basic_chariot", "chr_horse_biga_red"),
        ("basic_chariot_2", "chr_horse_biga_blue"),
        ("quadriga_chariot", "chr_horse_quadriga_gold"),
        ("basic_chariot_unified_nohorse", "chr_biga_red_nohorse"),
        ("basic_chariot_unified_nohorse_b", "chr_biga_blue_nohorse"),
        ("quadriga_chariot_unified_nohorse", "chr_quadriga_gold_nohorse"),
        ("basic_chariot_unified_destroyed", "chr_biga_red_destroyed"),
        ("basic_chariot_unified_destroyed_b", "chr_biga_blue_destroyed"),
        ("quadriga_chariot_unified_destroyed", "chr_quadriga_gold_destroyed"),
    ]:
        copy_from("acan", acan_chariot, src, dst)

    # ---- B. Imperia Draft Teams & Inventory Icons ----
    for src, dst in [
        ("scife_chariot23", "chr_horse_persian_scythed"),
        ("scife_chariot2", "chr_horse_heavy_quadriga"),
        ("scythian_cheriot5", "chr_horse_scythian_armored"),
        ("celtic_chariot_horse", "chr_horse_celtic"),
        ("bull_chariot", "chr_ox_team_heavy"),
        ("cow_chariot", "chr_cow_team_caravan"),
    ]:
        copy_from("imp", imp_horse, src, dst)

    for src, dst in [
        ("icon_hr_scife_chariot21", "chr_icon_heavy_quadriga"),
        ("icon_hr_scife_chariot22", "chr_icon_persian_scythed"),
        ("icon_hr_scythian_chariot3", "chr_icon_scythian_armored"),
        ("icon_hr_celtic_chariot1", "chr_icon_celtic"),
        ("icon_hr_bull_chariot", "chr_icon_ox_wagon"),
        ("icon_hr_cow_chariot", "chr_icon_covered_wagon"),
    ]:
        copy_from("imp", imp_icons, src, dst)

    # Helper to bake multi-part Imperia & WD9 unified chariots/wagons (attachable + destroyed)
    def bake_unified(mod_tag: str, dst_base: str, static_parts: list, wheel_parts: list):
        """
        static_parts: list of (cat, mesh_name, dx, dy, dz)
        wheel_parts:  list of (cat, mesh_name, dx, dy, dz)
        Creates:
          <dst_base>_nohorse   (Z_shift = -1.29, wheels 18-frame spinning!)
          <dst_base>_destroyed (Z_shift =  0.00, static tilted wreckage, no ef)
        """
        z_shift = -1.29
        live_meshes = []
        dead_meshes = []
        for cat, mname, dx, dy, dz in static_parts:
            assert mname in cat, f"Missing part {mname!r} in {mod_tag}"
            for sm in cat[mname]:
                live_meshes.append(translate_mesh(sm, dx, dy, dz + z_shift))
                dead_meshes.append(tilt_mesh_destroyed(translate_mesh(sm, dx, dy, dz), deg_x=7.0, deg_y=11.0))
        for cat, mname, dx, dy, dz in wheel_parts:
            assert mname in cat, f"Missing wheel {mname!r} in {mod_tag}"
            for sm in cat[mname]:
                w_live = add_wheel_spin_frames(translate_mesh(sm, dx, dy, dz + z_shift))
                live_meshes.append(w_live)
                # Destroyed wheel slightly cocked & sunk to ground
                dead_meshes.append(tilt_mesh_destroyed(translate_mesh(sm, dx, dy, max(dz - 0.12, 0.35)), deg_x=-8.0, deg_y=18.0))
        add_group(mod_tag, f"{dst_base}_nohorse", live_meshes)
        add_group(mod_tag, f"{dst_base}_destroyed", dead_meshes)

    # 1. Persian Scythed Biga
    bake_unified(
        "imp", "chr_persian_scythed",
        static_parts=[
            (imp_horse, "scife_chariot_1", 0.0, 0.0, 0.0),
            (imp_horse, "scife_chariot_0", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "chariot_22_l", +0.73, -2.20, +0.60),
            (imp_horse, "chariot_22_l", -0.73, -2.20, +0.60),
        ],
    )
    # 2. Heavy 4-Horse Gaugamela Scythed Quadriga
    bake_unified(
        "imp", "chr_heavy_quadriga",
        static_parts=[
            (imp_horse, "scythian_cheriot_1", 0.0, 0.0, 0.0),
            (imp_horse, "scythian_cheriot_0", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "quadro_r", +1.25, -2.20, +0.60),
            (imp_horse, "quadro_l", -1.25, -2.20, +0.60),
        ],
    )
    # 3. Scythian Armored Scythed Chariot
    bake_unified(
        "imp", "chr_scythian_armored",
        static_parts=[
            (imp_horse, "ar_scife_chariot_1", 0.0, 0.0, 0.0),
            (imp_horse, "ar_scife_chariot_0", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "quadro_r", +0.78, -2.20, +0.60),
            (imp_horse, "quadro_l", -0.78, -2.20, +0.60),
        ],
    )
    # 4. Celtic War Chariot
    bake_unified(
        "imp", "chr_celtic",
        static_parts=[
            (imp_horse, "celtic_chariot_l", 0.0, 0.0, 0.0),
            (imp_horse, "celtic_chariot_0", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "celtic_chariot_k", +0.76, -2.20, +0.56),
            (imp_horse, "celtic_chariot_k", -0.70, -2.20, +0.56),
        ],
    )
    # 5. Heavy 4-Wheel Ox War Wagon
    bake_unified(
        "imp", "chr_ox_wagon",
        static_parts=[
            (imp_horse, "bull_chariot_1", 0.0, 0.0, 0.0),
            (imp_horse, "bull_chariot_0", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "bull_chariot_r", +0.98, -2.20, +0.80),
            (imp_horse, "bull_chariot_l", -0.98, -2.20, +0.80),
            (imp_horse, "bull_chariot_r", +0.98, -4.80, +0.80),
            (imp_horse, "bull_chariot_l", -0.98, -4.80, +0.80),
        ],
    )
    # 6. Covered Caravan Tent Wagon
    bake_unified(
        "imp", "chr_covered_wagon",
        static_parts=[
            (imp_horse, "cow_chariot_1", 0.0, 0.0, 0.0),
            (imp_horse, "bull_chariot_0", 0.0, -2.20, 0.0),
            (imp_horse, "cow_chariot_t", 0.0, -2.20, 0.0),
            (imp_horse, "cow_chariot_tent", 0.0, -2.20, 0.0),
        ],
        wheel_parts=[
            (imp_horse, "bull_chariot_r", +0.98, -2.20, +0.80),
            (imp_horse, "bull_chariot_l", -0.98, -2.20, +0.80),
            (imp_horse, "bull_chariot_r", +0.98, -4.80, +0.80),
            (imp_horse, "bull_chariot_l", -0.98, -4.80, +0.80),
        ],
    )

    # ---- C. Wedding Dance Chariots, Draft Horses & Raft ----
    copy_from("wd", wd_horse, "chariot_horse_dest", "chr_horse_wd_dest")
    copy_from("wd", wd_horse, "chariot_horse_pali", "chr_horse_wd_pali")
    bake_unified(
        "wd", "chr_wd_spiked",
        static_parts=[
            (wd_wakka, "chariot_harness", 0.0, 0.0, +0.10),
            (wd_wakka, "chariot_rivet", 0.0, -2.50, 0.0),
        ],
        wheel_parts=[
            (wd_wakka, "chariot_spike_wheels", 0.0, -2.10, +0.57),
        ],
    )
    bake_unified(
        "wd", "chr_wd_classic",
        static_parts=[
            (wd_wakka, "chariot_harness", 0.0, 0.0, +0.10),
            (wd_wakka, "chariot", 0.0, -2.50, 0.0),
        ],
        wheel_parts=[
            (wd_wakka, "chariot_wheels", 0.0, -2.10, +0.57),
        ],
    )
    copy_from("wd", wd_art, "raft", "chr_wd_raft")

    # ---- D. PF_1.0 Hitchable Carts & Free-Deck Ferry ----
    for src, dst in [
        ("pw_cart_a", "chr_pw_cart_a"),
        ("pw_cart_b", "chr_pw_cart_b"),
        ("pw_hand_cart_a", "chr_pw_wheelbarrow"),
        ("pw_hand_cart_b", "chr_pw_hand_cart"),
    ]:
        copy_from("pf", pf_carts, src, dst)
    copy_from("pf", pf_ferry, "pw_ferry_boat", "chr_pw_ferry_boat")

    # ---- E. Classical Hippodrome & Camp Landmarks ----
    copy_from("acan", acan_rb2, "service_circus", "service_circus")
    copy_from("acan", acan_rb1, "b_circussevulus_t4", "b_circussevulus_t4")
    copy_from("acan", acan_rbg, "athenastatue01", "athenastatue01")
    copy_from("acan", acan_rb2, "statue_postament", "statue_postament")
    copy_from("acan", acan_rb2, "nudemalestatueposea", "nudemalestatueposea")
    copy_from("acan", acan_rb2, "urn02", "urn02")
    copy_from("acan", acan_nomads, "scythian_wagon", "scythian_wagon")
    copy_from("acan", acan_rb1, "winery_wine_cart_loaded", "winery_wine_cart_loaded")
    copy_from("acan", acan_rb1, "winery_wine_cart_empty", "winery_wine_cart_empty")

    # ---- F. Phase 2 Cross-Era Draft Teams (CSK Chu + 1866/ACWR + Modern Engine) ----
    csk_che_ma = {m["name"]: m for m in csk_zhanche["che_ma"]}
    assert all(k in csk_che_ma for k in ("che_ma", "che_ma.1", "che_ma.2", "che_ma.3", "che_ma.4", "che_ma.5", "che_ma.6"))

    # 1. Chu Warring States 3-horse team
    add_group("csk", "chr_horse_zhanguo_chu", [csk_che_ma["che_ma"], csk_che_ma["che_ma.1"], csk_che_ma["che_ma.2"]])
    # 2. Western 2-horse draft pair (aligned to 1866 yoke_and_straps trace corridors X=-0.48, +0.45)
    add_group("csk", "chr_horse_west_pair", [
        translate_mesh(csk_che_ma["che_ma"], -0.48, 0.0, 0.0),
        translate_mesh(csk_che_ma["che_ma"], +0.45, 0.0, 0.0),
    ])
    # 3. 1866 Stagecoach 4-horse 2x2 tandem team
    add_group("csk", "chr_horse_stagecoach_quad", [
        translate_mesh(csk_che_ma["che_ma"], -0.48, 0.00, 0.0),
        translate_mesh(csk_che_ma["che_ma"], +0.45, 0.00, 0.0),
        translate_mesh(csk_che_ma["che_ma"], -0.48, +2.60, 0.0),
        translate_mesh(csk_che_ma["che_ma"], +0.45, +2.60, 0.0),
    ])
    # 4. Invisible 1mm micro-triangle engine horse for modern motorcycles/cars/APCs
    add_group("csk", "chr_horse_modern_engine", [make_micro_engine_horse("chr_horse_modern_engine", "bareback_horse_1")])

    def emit_live_and_dead(
        dst_base: str,
        static_tagged: list,
        wheel_tagged: list,
        custom_dead_tagged=None,
        extra_live_only_tagged=None,
    ):
        """Emit <dst_base>_nohorse (z_shift=-1.29, 18-frame wheels) and <dst_base>_destroyed."""
        z_shift = -1.29
        live_tagged = []
        dead_tagged = []
        for mtag, sm in static_tagged:
            live_tagged.append((mtag, translate_mesh(sm, 0.0, 0.0, z_shift)))
            if custom_dead_tagged is None:
                dead_tagged.append((mtag, tilt_mesh_destroyed(clone_mesh(sm), deg_x=6.0, deg_y=9.0)))
        for mtag, wm in wheel_tagged:
            live_tagged.append((mtag, add_wheel_spin_frames(translate_mesh(wm, 0.0, 0.0, z_shift))))
            if custom_dead_tagged is None:
                dead_tagged.append((mtag, tilt_mesh_destroyed(translate_mesh(wm, 0.0, 0.0, -0.05), deg_x=-8.0, deg_y=15.0)))
        if extra_live_only_tagged:
            for mtag, em in extra_live_only_tagged:
                live_tagged.append((mtag, translate_mesh(em, 0.0, 0.0, z_shift)))
        if custom_dead_tagged is not None:
            dead_tagged = custom_dead_tagged
        add_tagged_group(f"{dst_base}_nohorse", live_tagged)
        add_tagged_group(f"{dst_base}_destroyed", dead_tagged)

    # ---- G. 11 New Vehicles (CSK Chu + 1866/ACWR Horse-Drawn + DZB Modern) ----
    # 12. Chu Warring States 3-Horse Chariot (Bone 0 dy=+0.68m compensation on live nohorse; unshifted wreckage)
    emit_live_and_dead(
        "chr_zhanguo_chu",
        static_tagged=[
            ("csk", translate_mesh(csk_che_ma["che_ma.3"], 0.0, +0.68, 0.0)),
            ("csk", translate_mesh(csk_che_ma["che_ma.5"], 0.0, +0.68, 0.0)),
            ("csk", translate_mesh(csk_che_ma["che_ma.6"], 0.0, +0.68, 0.0)),
        ],
        wheel_tagged=[("csk", translate_mesh(csk_che_ma["che_ma.4"], 0.0, +0.68, 0.0))],
        custom_dead_tagged=[
            ("csk", tilt_mesh_destroyed(clone_mesh(csk_che_ma["che_ma.3"]), deg_x=6.0, deg_y=9.0)),
            ("csk", tilt_mesh_destroyed(clone_mesh(csk_che_ma["che_ma.5"]), deg_x=6.0, deg_y=9.0)),
            ("csk", tilt_mesh_destroyed(clone_mesh(csk_che_ma["che_ma.6"]), deg_x=6.0, deg_y=9.0)),
            ("csk", tilt_mesh_destroyed(translate_mesh(csk_che_ma["che_ma.4"], 0.0, 0.0, -0.05), deg_x=-8.0, deg_y=15.0)),
        ],
    )

    # 13. 1866 4-Horse Tandem Stagecoach (Bone 0 dy=-3.28m + twin yoke_and_straps + 18-frame LBS lead horses!)
    sc_st, sc_wh = split_mesh_by_bfs(
        w1866_props["stagecoach"][0],
        lambda n, xb, yb, zb: ("wheel", (xb[0] > 0, yb[0] > 0)) if n == 224 else "static",
    )
    assert len(sc_wh) == 4, f"Expected 4 stagecoach wheels, got {len(sc_wh)}"
    lead_horse_l = bake_vertex_animated_lead_horse(csk_che_ma["che_ma"], skel_horse, anim_horse, -0.48, +3.28, 0.0, phase_offset=0)
    lead_horse_r = bake_vertex_animated_lead_horse(csk_che_ma["che_ma"], skel_horse, anim_horse, +0.45, +3.28, 0.0, phase_offset=4)
    emit_live_and_dead(
        "chr_stagecoach",
        static_tagged=[
            *[("w1866", translate_mesh(m, 0.0, -3.28, +0.05)) for m in sc_st],
            ("w1866", translate_mesh(w1866_props["middle_bar"][0], 0.0, -3.28, +0.05)),
            ("w1866", translate_mesh(w1866_props["yoke_and_straps"][0], 0.0, -3.28, +0.05)),
            ("w1866", translate_mesh(w1866_props["yoke_and_straps"][0], 0.0, -0.68, +0.05)),
        ],
        wheel_tagged=[("w1866", translate_mesh(m, 0.0, -3.28, +0.05)) for m in sc_wh],
        custom_dead_tagged=[("w1866", translate_mesh(w1866_props["stagecoach_burnt1"][0], 0.0, -3.88, +0.064))],
        extra_live_only_tagged=[("csk", lead_horse_l), ("csk", lead_horse_r)],
    )

    # 14. 1866 2-Horse Prisoner Wagon (Bone 0 dy=-3.28m)
    pw_st, pw_wh = split_mesh_by_bfs(
        w1866_props["prisoner_wagon"][0],
        lambda n, xb, yb, zb: ("wheel", (xb[0] > 0, yb[0] > 0)) if n == 224 else "static",
    )
    assert len(pw_wh) == 4, f"Expected 4 prisoner_wagon wheels, got {len(pw_wh)}"
    emit_live_and_dead(
        "chr_prisoner_wagon",
        static_tagged=[
            *[("w1866", translate_mesh(m, 0.0, -3.28, +0.05)) for m in pw_st],
            ("w1866", translate_mesh(w1866_props["middle_bar_b"][0], 0.0, -3.28, +0.05)),
            ("w1866", translate_mesh(w1866_props["yoke_and_straps"][0], 0.0, -3.28, +0.05)),
        ],
        wheel_tagged=[("w1866", translate_mesh(m, 0.0, -3.28, +0.05)) for m in pw_wh],
    )

    # 15. ACWR 2-Horse Covered Wagon (Bone 0 dy=-2.65m body, -3.28m yoke_and_straps)
    acwr_ww = {m["name"]: m for m in acwr_sp4["west_wagon"]}
    ww_st, ww_wh = split_mesh_by_bfs(
        strip_rigging(acwr_ww["west_wagon"]),
        lambda n, xb, yb, zb: ("wheel", (xb[0] > 0, yb[0] > 0)) if n in (120, 75) else "static",
    )
    assert len(ww_wh) == 4, f"Expected 4 west_wagon wheels, got {len(ww_wh)}"
    emit_live_and_dead(
        "chr_west_wagon",
        static_tagged=[
            *[("acwr", translate_mesh(m, 0.0, -2.65, +0.07)) for m in ww_st],
            ("acwr", translate_mesh(strip_rigging(acwr_ww["west_wagon.1"]), 0.0, -2.65, +0.07)),
            ("acwr", translate_mesh(strip_rigging(acwr_ww["west_wagon.2"]), 0.0, -2.65, +0.07)),
            ("w1866", translate_mesh(w1866_props["yoke_and_straps"][0], 0.0, -3.28, +0.05)),
        ],
        wheel_tagged=[("acwr", translate_mesh(m, 0.0, -2.65, +0.07)) for m in ww_wh],
    )

    # 16. ACWR 2-Horse Flatbed Supply Wagon (rotated Z180, yoke_and_straps at dy=-3.28m)
    acwr_wc = {m["name"]: rotate_mesh_z180(strip_rigging(m)) for m in acwr_misce["wagon_cart"]}
    wc_st, wc_wh = split_mesh_by_bfs(
        acwr_wc["wagon_cart.2"],
        lambda n, xb, yb, zb: ("wheel", (xb[0] > 0, yb[0] > -1.0)) if n == 590 else "static",
    )
    assert len(wc_wh) == 4, f"Expected 4 supply wagon wheels, got {len(wc_wh)}"
    emit_live_and_dead(
        "chr_supply_wagon",
        static_tagged=[
            *[("acwr", translate_mesh(acwr_wc[k], 0.0, -2.25, +0.647)) for k in ("wagon_cart", "wagon_cart.1", "wagon_cart.3", "wagon_cart.4", "wagon_cart.5")],
            *[("acwr", translate_mesh(m, 0.0, -2.25, +0.647)) for m in wc_st],
            ("w1866", translate_mesh(w1866_props["yoke_and_straps"][0], 0.0, -3.28, +0.05)),
        ],
        wheel_tagged=[("acwr", translate_mesh(m, 0.0, -2.25, +0.647)) for m in wc_wh],
    )

    # 17. DZB Harley Flames Heavy Motorcycle (scaled 0.62x)
    hl_static = []
    hl_wheels = []
    for m in dzb_harleys["harley"]:
        if m["mat"] == "northerner_horse_black":
            continue
        sm = scale_mesh(strip_rigging(m), 0.62)
        if m["name"] == "harley.3":
            wst, wwh = split_mesh_by_bfs(
                sm,
                lambda n, xb, yb, zb: ("wheel", "front" if yb[0] > 0.5 else "rear"),
            )
            hl_static.extend([("dzb", translate_mesh(x, 0.0, -0.20, 0.0)) for x in wst])
            hl_wheels.extend([("dzb", translate_mesh(x, 0.0, -0.20, 0.0)) for x in wwh])
        else:
            hl_static.append(("dzb", translate_mesh(sm, 0.0, -0.20, 0.0)))
    assert len(hl_wheels) == 2, f"Expected 2 harley wheels, got {len(hl_wheels)}"
    emit_live_and_dead("chr_moto_harley", hl_static, hl_wheels)

    # 18. DZB BMW/Panzer Heavy Motorcycle (scaled 0.82x)
    pz_static = []
    pz_wheels = []
    for m in dzb_newrides["panzercycle"]:
        sm = strip_rigging(m)
        if m["name"] == "panzercycle.7":
            wst, wwh = split_mesh_by_bfs(
                sm,
                lambda n, xb, yb, zb: ("wheel", "front" if yb[0] > 0.5 else "rear") if (n == 160 and yb[1] < 2.20) else "static",
            )
            pz_static.extend([("dzb", translate_mesh(scale_mesh(x, 0.82), 0.0, -0.25, 0.0)) for x in wst])
            pz_wheels.extend([("dzb", translate_mesh(scale_mesh(x, 0.82), 0.0, -0.25, 0.0)) for x in wwh])
        else:
            pz_static.append(("dzb", translate_mesh(scale_mesh(sm, 0.82), 0.0, -0.25, 0.0)))
    assert len(pz_wheels) == 2, f"Expected 2 panzercycle wheels, got {len(pz_wheels)}"
    emit_live_and_dead("chr_moto_panzer", pz_static, pz_wheels)

    # 19. DZB 1970 Pontiac GTO Muscle Car (baked dummy driver stripped)
    gto_static = []
    gto_wheels = []
    for m in dzb_newrides["pontiacgto"]:
        if not m["mat"].startswith("texture_"):
            continue
        sm = strip_rigging(m)
        if m["mat"] == "texture_14":
            wst, wwh = split_mesh_by_bfs(
                sm,
                lambda n, xb, yb, zb: ("wheel", "front" if yb[0] > 0.5 else "rear"),
            )
            gto_static.extend([("dzb", translate_mesh(x, -0.074, -0.55, +0.152)) for x in wst])
            gto_wheels.extend([("dzb", translate_mesh(x, -0.074, -0.55, +0.152)) for x in wwh])
        else:
            gto_static.append(("dzb", translate_mesh(sm, -0.074, -0.55, +0.152)))
    assert len(gto_wheels) == 2, f"Expected 2 GTO wheel axles, got {len(gto_wheels)}"
    emit_live_and_dead("chr_car_gto", gto_static, gto_wheels)

    # 20. DZB Military Open-Top Jeep (rear tailgate spare tire kept static!)
    jp_static = []
    jp_wheels = []
    for m in dzb_veh1["jeep_a"]:
        sm = clone_mesh(m)
        if m["mat"] == "vehicle_jeep_outside_a":
            wst, wwh = split_mesh_by_bfs(
                sm,
                lambda n, xb, yb, zb: ("wheel", "front" if yb[0] > 0.0 else "rear") if (n == 129 and zb[0] < 0.15) else "static",
            )
            jp_static.extend([("dzb", translate_mesh(x, 0.0, +0.05, 0.0)) for x in wst])
            jp_wheels.extend([("dzb", translate_mesh(x, 0.0, +0.05, 0.0)) for x in wwh])
        else:
            jp_static.append(("dzb", translate_mesh(sm, 0.0, +0.05, 0.0)))
    assert len(jp_wheels) == 2, f"Expected 2 jeep wheel axles, got {len(jp_wheels)}"
    emit_live_and_dead("chr_car_jeep", jp_static, jp_wheels)

    # 21. DZB Raider Pickup Truck (truck[0] only, baked dummy driver stripped)
    tr_base = strip_rigging(dzb_veh2["truck"][0])
    assert tr_base["mat"] == "vehicle_pickup_new"
    tr_st, tr_wh = split_mesh_by_bfs(
        tr_base,
        lambda n, xb, yb, zb: ("wheel", "front" if yb[0] > 1.0 else "rear") if n == 74 else "static",
    )
    assert len(tr_wh) == 2, f"Expected 2 pickup wheel axles, got {len(tr_wh)}"
    emit_live_and_dead(
        "chr_truck_pickup",
        [("dzb", translate_mesh(x, -0.015, -1.55, +0.067)) for x in tr_st],
        [("dzb", translate_mesh(x, -0.015, -1.55, +0.067)) for x in tr_wh],
    )

    # 22. DZB Modern Wheeled APC (scaled 1.15x, centered +0.27m, all 9 wheel axles spinning)
    apc_static = []
    apc_wheels = []
    for m in dzb_newrides["apc"]:
        sm = strip_rigging(m)
        if m["name"] == "apc.7":
            wst, wwh = split_mesh_by_bfs(
                sm,
                lambda n, xb, yb, zb: ("wheel", round(0.5 * (yb[0] + yb[1]), 1)),
            )
            apc_static.extend([("dzb", translate_mesh(scale_mesh(x, 1.15), +0.27, -0.95, 0.0)) for x in wst])
            apc_wheels.extend([("dzb", translate_mesh(scale_mesh(x, 1.15), +0.27, -0.95, 0.0)) for x in wwh])
        else:
            apc_static.append(("dzb", translate_mesh(scale_mesh(sm, 1.15), +0.27, -0.95, 0.0)))
    assert len(apc_wheels) >= 6, f"Expected >=6 APC wheel axles, got {len(apc_wheels)}"
    emit_live_and_dead("chr_apc_modern", apc_static, apc_wheels)

    # -----------------------------------------------------------------------
    # 4. Sanitize materials & textures (SPLIT skin/static + mod-local DDS priority + tangent-safe)
    # -----------------------------------------------------------------------
    emitted_tex = {}  # tex_name -> raw record
    emitted_mat = {}  # mat_name -> raw record
    mat_map_cache = {}  # (mod_tag, orig_mat, is_skinned, has_tan) -> final_mat_name
    skin_mat_users = {}
    static_mat_users = {}
    copied_dds = 0

    def ensure_tex(mod_tag: str, orig_stem: str) -> str:
        nonlocal copied_dds
        if not orig_stem or orig_stem.lower() == "none":
            return "none"
        # Search mod textures first, then Native Textures
        src_mod = itn.find_dds_file(orig_stem, [mod_meta[mod_tag]["tex_dirs"][0]])
        if src_mod is None:
            # Native texture — check game/Textures, keep lowercase stem without duplicating DDS if native!
            src_wb = itn.find_dds_file(orig_stem, [WB_TEX])
            if src_wb is not None:
                clean = src_wb.stem.lower()
                if clean not in emitted_tex:
                    emitted_tex[clean] = make_tex_raw(clean + ".dds", 0)
                return clean
            raise FileNotFoundError(f"Missing DDS texture {orig_stem!r} for mod {mod_tag}")
        dst_stem = sanitize_tex_stem(mod_tag, orig_stem)
        dst_path = OUT_TEX / f"{dst_stem}.dds"
        if not dst_path.is_file():
            shutil.copy2(src_mod, dst_path)
            copied_dds += 1
        if dst_stem not in emitted_tex:
            emitted_tex[dst_stem] = make_tex_raw(dst_stem + ".dds", 0)
        return dst_stem

    # First check which (mod_tag, orig_mat) are used with different (is_skin, has_tan) combos
    usage_flags = {}
    for mod_tag, m in geo_entries:
        is_skin = len(m["bones"]) > 0
        has_tan = bool(m["flags"] & 0x10000)
        key = (mod_tag, m["mat"])
        usage_flags.setdefault(key, set()).add((is_skin, has_tan))

    mesh_recs = []
    wheel_anim_count = 0
    for mod_tag, m in geo_entries:
        orig_mat = m["mat"]
        is_skin = len(m["bones"]) > 0
        has_tan = bool(m["flags"] & 0x10000)

        # Mod-local DDS override check (crucial for ACWR objects.dds / planks_2.dds!)
        mod_has_local_dds = False
        if orig_mat in mod_meta[mod_tag]["mats"]:
            md1 = mod_meta[mod_tag]["mats"][orig_mat]["d1"]
            if md1 and md1.lower() != "none":
                mod_has_local_dds = itn.find_dds_file(md1, [mod_meta[mod_tag]["tex_dirs"][0]]) is not None

        if (orig_mat in common_mats) and (not mod_has_local_dds):
            com_info = common_mats[orig_mat]
            com_sh = com_info["shader"].lower()
            com_is_skin = (("skin" in com_sh) and ("noskin" not in com_sh)) or ("agent_shader" in com_sh)
            com_is_bump = ("bump" in com_sh) or ("dot3" in com_sh)
            if (is_skin == com_is_skin) and (not com_is_bump or has_tan) and ((com_info["flags"] & 0xC0000) == 0):
                final_mat = orig_mat
            else:
                ckey = (mod_tag, orig_mat, is_skin, has_tan)
                if ckey not in mat_map_cache:
                    suffix = ("skin_" if is_skin else "static_") + ("tan_" if has_tan else "")
                    new_mname = f"chr_mat_{suffix}{orig_mat}".lower().replace(" ", "_").replace(".", "_")
                    raw_bp = bool(com_info["bp"] and com_info["bp"].lower() != "none")
                    raw_sp = bool(com_info["sp"] and com_info["sp"].lower() != "none")
                    new_sh, use_bp, extra_fl = sanitize_shader_for_usage(
                        is_skin, has_tan, com_info["flags"], com_info["shader"], orig_mat, raw_bp, raw_sp
                    )
                    final_fl = sanitize_mat_flags(is_skin, com_info["flags"], extra_fl)
                    emitted_mat[new_mname] = make_mat_raw(
                        new_mname, final_fl, new_sh,
                        com_info["d1"], com_info["d2"],
                        com_info["bp"] if use_bp else "none",
                        com_info["ev"], com_info["sp"], com_info["tail16"]
                    )
                    mat_map_cache[ckey] = new_mname
                final_mat = mat_map_cache[ckey]
        else:
            ckey = (mod_tag, orig_mat, is_skin, has_tan)
            if ckey not in mat_map_cache:
                assert orig_mat in mod_meta[mod_tag]["mats"], f"Missing material {orig_mat!r} in {mod_tag}"
                info = mod_meta[mod_tag]["mats"][orig_mat]
                both = len(usage_flags[(mod_tag, orig_mat)]) > 1
                suffix = (("skin_" if is_skin else "static_") + ("tan_" if has_tan else "")) if both else ""
                new_mname = f"chr_mat_{mod_tag}_{suffix}{orig_mat}".lower().replace(" ", "_").replace(".", "_")
                has_bp = bool(info["bp"] and info["bp"].lower() != "none")
                has_sp = bool(info["sp"] and info["sp"].lower() != "none")
                new_sh, use_bp, extra_fl = sanitize_shader_for_usage(
                    is_skin, has_tan, info["flags"], info["shader"], orig_mat, has_bp, has_sp
                )
                final_fl = sanitize_mat_flags(is_skin, info["flags"], extra_fl)
                d1 = ensure_tex(mod_tag, info["d1"])
                d2 = ensure_tex(mod_tag, info["d2"]) if (info["d2"] and info["d2"].lower() != "none") else "none"
                bp = ensure_tex(mod_tag, info["bp"]) if use_bp else "none"
                ev = ensure_tex(mod_tag, info["ev"]) if (info["ev"] and info["ev"].lower() != "none") else "none"
                sp = ensure_tex(mod_tag, info["sp"]) if has_sp else "none"
                emitted_mat[new_mname] = make_mat_raw(
                    new_mname, final_fl, new_sh, d1, d2, bp, ev, sp, info["tail16"]
                )
                mat_map_cache[ckey] = new_mname
            final_mat = mat_map_cache[ckey]

        m["mat"] = final_mat
        if is_skin:
            skin_mat_users[final_mat] = m["name"]
        else:
            static_mat_users[final_mat] = m["name"]
        if m["ef_cnt"] == 17:
            wheel_anim_count += 1
        mesh_recs.append(brf_helper.pack_mesh_full(m))

    # Strict zero-overlap safety assertion!
    overlap = set(skin_mat_users) & set(static_mat_users)
    assert not overlap, f"CRITICAL: Materials shared between skinned and static meshes: {overlap}"

    # 5. Extract, translate & procedurally build Collision Bodies
    body_recs = []
    body_specs = [
        (ACAN_DIR / "Resource" / "chariot.brf", "bo_basic_chariot_unified_nohorse", "bo_basic_chariot_unified_nohorse", 0, 0, 0),
        (ACAN_DIR / "Resource" / "chariot.brf", "bo_basic_chariot_unified_destroyed", "bo_basic_chariot_unified_destroyed", 0, 0, 0),
        (IMP_DIR / "Resource" / "horse.brf", "bo_bull_chariot_0", "bo_chr_ox_wagon_nohorse", 0.0, -2.20, -1.29),
        (IMP_DIR / "Resource" / "horse.brf", "bo_bull_chariot_0", "bo_chr_ox_wagon_destroyed", 0.0, -2.20, 0.0),
        (W1866_DIR / "Resource" / "1866_scene_props.brf", "bo_stagecoach", "bo_chr_stagecoach_nohorse", 0.0, -3.35, -1.24),
        (W1866_DIR / "Resource" / "1866_scene_props.brf", "bo_stagecoach", "bo_chr_stagecoach_destroyed", 0.0, -3.88, +0.05),
        (WD_DIR / "Resource" / "art.brf", "bo_raft", "bo_chr_wd_raft", 0, 0, 0),
        (PF_DIR / "Resource" / "pw_carts.brf", "bo_pw_cart_a", "bo_chr_pw_cart_a", 0, 0, 0),
        (PF_DIR / "Resource" / "pw_carts.brf", "bo_pw_cart_b", "bo_chr_pw_cart_b", 0, 0, 0),
        (PF_DIR / "Resource" / "pw_carts.brf", "bo_pw_hand_cart_a", "bo_chr_pw_wheelbarrow", 0, 0, 0),
        (PF_DIR / "Resource" / "pw_carts.brf", "bo_pw_hand_cart_b", "bo_chr_pw_hand_cart", 0, 0, 0),
        (PF_DIR / "Resource" / "pw_ferry_boat.brf", "bo_pw_ferry_boat", "bo_chr_pw_ferry_boat", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_service_circus", "bo_service_circus", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_b_circussevulus_t4", "bo_b_circussevulus_t4", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_athenastatue01", "bo_athenastatue01", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_statue_postament", "bo_statue_postament", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_nudemalestatueposea", "bo_nudemalestatueposea", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_urn02", "bo_urn02", 0, 0, 0),
        (ACAN_DIR / "Resource" / "sceneprops_nomads.brf", "bo_scythian_wagon", "bo_scythian_wagon", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_winery_wine_cart_loaded", "bo_winery_wine_cart_loaded", 0, 0, 0),
        (ACAN_DIR / "Resource" / "roman_buildings_collision_mesh.brf", "bo_winery_wine_cart_empty", "bo_winery_wine_cart_empty", 0, 0, 0),
    ]
    for src_path, src_b, dst_b, dx, dy, dz in body_specs:
        raw_b, pts = translate_body_raw(src_path, src_b, dst_b, dx, dy, dz)
        body_recs.append(raw_b)
        if dst_b in ("bo_chr_ox_wagon_nohorse", "bo_chr_stagecoach_nohorse"):
            ym = max(p[1] for p in pts)
            zn = min(p[2] for p in pts)
            print(f"[Body Check] {dst_b}: Y_max={ym:.2f} (must be <= -0.65), Z_min={zn:.2f}")
            assert ym <= -0.65, f"Wagon body collides with horses: {dst_b} Y_max={ym}"

    box_body_specs = [
        # Horse-safe Chu chariot & Western / Civil War wagon colliders (Y_max <= -0.65 in Bone-0 space)
        ("bo_chr_zhanguo_chu_nohorse", [(-1.02, +1.02, -2.86, -1.15, -0.80, +0.35)]),
        ("bo_chr_zhanguo_chu_destroyed", [(-1.02, +1.02, -3.54, -1.80, +0.05, +1.60)]),
        ("bo_chr_prisoner_wagon_nohorse", [(-1.18, +1.14, -6.35, -0.95, -1.24, +1.95)]),
        ("bo_chr_prisoner_wagon_destroyed", [(-1.18, +1.14, -6.95, -1.45, +0.05, +3.24)]),
        ("bo_chr_west_wagon_nohorse", [(-1.02, +1.04, -4.25, -1.15, -1.22, +1.75)]),
        ("bo_chr_west_wagon_destroyed", [(-1.02, +1.04, -4.95, -1.85, +0.07, +3.04)]),
        ("bo_chr_supply_wagon_nohorse", [(-1.12, +1.12, -5.30, -1.35, -1.22, +0.35)]),
        ("bo_chr_supply_wagon_destroyed", [(-1.12, +1.12, -5.30, -1.35, +0.07, +1.64)]),
        # Modern hollow-core colliders (central horse capsule + left door [F] raycast gap open!)
        ("bo_chr_moto_nohorse", [(-0.30, +0.30, -1.48, -1.14, -1.05, -0.25)]),
        ("bo_chr_moto_destroyed", [(-0.35, +0.35, -1.45, +1.55, +0.05, +1.05)]),
        ("bo_chr_car_sedan_nohorse", [
            (+0.64, +1.12, -2.35, +2.50, -1.05, +0.25),
            (-1.12, -0.64, -2.35, -0.45, -1.05, +0.25),
            (-1.12, -0.64, +0.55, +2.50, -1.05, +0.25),
            (-1.10, +1.10, -2.35, -1.15, -1.05, +0.20),
        ]),
        ("bo_chr_car_sedan_destroyed", [(-1.12, +1.12, -2.35, +2.50, +0.10, +1.55)]),
        ("bo_chr_car_jeep_nohorse", [
            (+0.64, +1.05, -2.25, +2.15, -1.05, +0.22),
            (-1.05, -0.64, -2.25, -0.45, -1.05, +0.22),
            (-1.05, -0.64, +0.55, +2.15, -1.05, +0.22),
            (-1.02, +1.02, -2.25, -1.15, -1.05, +0.15),
        ]),
        ("bo_chr_car_jeep_destroyed", [(-1.05, +1.05, -2.25, +2.15, +0.10, +1.65)]),
        ("bo_chr_car_pickup_nohorse", [
            (+0.65, +1.22, -3.30, +2.55, -1.05, +0.30),
            (-1.22, -0.65, -3.30, -0.45, -1.05, +0.30),
            (-1.22, -0.65, +0.55, +2.55, -1.05, +0.30),
            (-1.20, +1.20, -3.30, -1.15, -1.05, -0.15),
        ]),
        ("bo_chr_car_pickup_destroyed", [(-1.22, +1.22, -3.30, +2.55, +0.10, +1.85)]),
        ("bo_chr_apc_nohorse", [
            (+0.66, +1.28, -2.45, +2.35, -1.10, +0.75),
            (-1.28, -0.66, -2.45, -0.45, -1.10, +0.75),
            (-1.28, -0.66, +0.55, +2.35, -1.10, +0.75),
            (-1.26, +1.26, -2.45, -1.15, -1.10, +0.75),
        ]),
        ("bo_chr_apc_destroyed", [(-1.28, +1.28, -2.45, +2.35, +0.10, +2.05)]),
    ]
    for dst_b, boxes in box_body_specs:
        raw_b, pts = make_box_body_raw(dst_b, boxes)
        body_recs.append(raw_b)
        if dst_b.endswith("_wagon_nohorse"):
            ym = max(p[1] for p in pts)
            zn = min(p[2] for p in pts)
            print(f"[Body Check] {dst_b}: Y_max={ym:.2f} (must be <= -0.65), Z_min={zn:.2f}")
            assert ym <= -0.65, f"Wagon body collides with horses: {dst_b} Y_max={ym}"

    mat_brf = OUT_RES / "chariot_pack_mat.brf"
    geo_brf = OUT_RES / "chariot_pack_geo.brf"
    write_brf(mat_brf, [
        ("texture", [emitted_tex[k] for k in sorted(emitted_tex)]),
        ("material", [emitted_mat[k] for k in sorted(emitted_mat)]),
    ])
    write_brf(geo_brf, [
        ("mesh", mesh_recs),
        ("body", body_recs),
    ])

    print(f"[Textures] Copied {copied_dds} DDS files (total declared: {len(emitted_tex)})")
    print(f"[Mat BRF]  Wrote {mat_brf.name} ({len(emitted_mat)} materials, 0 skin/static overlap, {mat_brf.stat().st_size} B)")
    print(f"[Geo BRF]  Wrote {geo_brf.name} ({len(mesh_recs)} submeshes, {wheel_anim_count} 18-frame wheel anims, {len(body_recs)} bodies, {geo_brf.stat().st_size} B)")


if __name__ == "__main__":
    build_assets()
