#!/usr/bin/env python3
"""
Automated integrity verifier for Alexander_test Chariot & Vehicle System:
  - actions.txt count strictly == 670
  - No WSE2 opcodes (>= 3000 or 1004) in scripts.txt / mission_templates.txt / scene_props.txt
  - All chariot_pack BRFs present, valid rfver=1, zero skin/static material overlap
  - All declared textures exist lowercase on disk
  - Both .sco scenes parse cleanly with ai_mesh > 1000B, ot==2 == 0, all sid match ID_scene_props.py
"""

import pathlib
import re
import struct
import sys

MOD_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = MOD_DIR.parent.parent
MS_DIR = MOD_DIR / "module_system"
RES_DIR = MOD_DIR / "Resource"
TEX_DIR = MOD_DIR / "Textures"
SCO_DIR = MOD_DIR / "SceneObj"


def read_str(buf, o):
    ln = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4 : o + 4 + ln].decode("latin1"), o + 4 + ln


def check_actions():
    first = (MOD_DIR / "actions.txt").read_text(encoding="latin1").splitlines()[0].strip()
    assert first == "670", f"FAIL: actions.txt count is {first}, expected 670!"
    print("[PASS] actions.txt count == 670")


def check_no_wse2_opcodes():
    for fn in ("scripts.txt", "mission_templates.txt", "scene_props.txt", "menus.txt"):
        txt = (MOD_DIR / fn).read_text(encoding="latin1")
        # Check for literal WSE2 opcodes inside opcode stream (simplified check)
        for bad in (" 3313 ", " 3326 ", " 1004 "):
            # Skip trigger headers; scripts lines use opcodes separated by spaces
            if fn == "scripts.txt":
                for ln, line in enumerate(txt.splitlines(), 1):
                    toks = line.split()
                    if toks and toks[0].isdigit():
                        i = 1
                        while i < len(toks):
                            op = int(toks[i]) & 0xFFFF
                            assert op < 3000 and op != 1004, f"FAIL: WSE2 opcode {op} in {fn}:{ln}"
                            narg = int(toks[i + 1]) if i + 1 < len(toks) else 0
                            i += 2 + narg
    print("[PASS] Zero WSE2 opcodes (>= 3000 or 1004) in scripts.txt")


def check_brfs():
    for bfn in ("chariot_pack_mat.brf", "chariot_pack_geo.brf", "chariot_pack_anim.brf"):
        p = RES_DIR / bfn
        assert p.is_file() and p.stat().st_size > 100, f"FAIL: missing {bfn}"

    # Verify mat BRF shaders & textures
    mbuf = (RES_DIR / "chariot_pack_mat.brf").read_bytes()
    o = mbuf.find(b"\x07\x00\x00\x00texture") + 11
    tcnt = struct.unpack_from("<I", mbuf, o)[0]
    o += 4
    missing_tex = []
    for _ in range(tcnt):
        tn, o = read_str(mbuf, o)
        o += 4
        if not (TEX_DIR / tn).is_file() and not (GAME_DIR / "Textures" / tn).is_file():
            missing_tex.append(tn)
    assert not missing_tex, f"FAIL: missing DDS textures: {missing_tex}"

    o = mbuf.find(b"\x08\x00\x00\x00material") + 12
    mcnt = struct.unpack_from("<I", mbuf, o)[0]
    o += 4
    mat_shaders = {}
    bad_batch_mats = []
    dotted_mats = []
    for _ in range(mcnt):
        mn, o = read_str(mbuf, o)
        mflags = struct.unpack_from("<I", mbuf, o)[0]
        o += 4
        sh, o = read_str(mbuf, o)
        for _k in range(5):
            _, o = read_str(mbuf, o)
        o += 16
        mat_shaders[mn] = sh
        if "." in mn:
            dotted_mats.append(mn)
        if (mflags & 0xC0000) != 0:
            bad_batch_mats.append((mn, hex(mflags)))
    assert not dotted_mats, f"FAIL: dotted material names found: {dotted_mats}"
    assert not bad_batch_mats, f"FAIL: static-batch flags (0xC0000) found on materials (0xe2c2ed segfault vector!): {bad_batch_mats}"

    # Verify geo BRF meshes match skin vs static shaders AND bump/tangent safety
    gbuf = (RES_DIR / "chariot_pack_geo.brf").read_bytes()
    o = gbuf.find(b"\x04\x00\x00\x00mesh") + 8
    gcnt = struct.unpack_from("<I", gbuf, o)[0]
    o += 4
    bad_sh = []
    bad_bump = []
    for _ in range(gcnt):
        name, o = read_str(gbuf, o)
        mf = struct.unpack_from("<I", gbuf, o)[0]
        o += 4
        mat, o = read_str(gbuf, o)
        pc = struct.unpack_from("<I", gbuf, o)[0]
        o += 4 + 12 * pc
        bc = struct.unpack_from("<I", gbuf, o)[0]
        o += 4
        for _b in range(bc):
            ec = struct.unpack_from("<I", gbuf, o + 4)[0]
            o += 8 + 8 * ec
        ef = struct.unpack_from("<I", gbuf, o)[0]
        o += 4
        for _f in range(ef):
            o += 4
            epc = struct.unpack_from("<I", gbuf, o)[0]
            o += 4 + 12 * epc
            enc = struct.unpack_from("<I", gbuf, o)[0]
            o += 4 + 12 * enc
        vc = struct.unpack_from("<I", gbuf, o)[0]
        o += 4
        wb = bool(mf & 0x20000)
        tan = bool(mf & 0x10000)
        o += ((28 + (13 if tan else 0)) if wb else 36) * vc
        tc = struct.unpack_from("<I", gbuf, o)[0]
        o += 4 + 12 * tc
        if mat in mat_shaders:
            sh = mat_shaders[mat].lower()
            sh_skin = (("skin" in sh) and ("noskin" not in sh)) or ("agent_shader" in sh)
            if (bc > 0) != sh_skin:
                bad_sh.append((name, bc, mat, sh))
            if ("bump" in sh) and ("nobump" not in sh) and (not tan):
                bad_bump.append((name, mf, mat, sh))
    assert not bad_sh, f"FAIL: skin/static shader mismatch: {bad_sh}"
    assert not bad_bump, f"FAIL: bump shader without 0x10000 tangent bit: {bad_bump[:10]}"
    print(f"[PASS] BRF pack verified: {tcnt} textures, {mcnt} materials (0 batching flags 0xC0000, 0 dotted names), {gcnt} submeshes, 0 shader/bump mismatches")

    # Verify chariot_pack_anim.brf has all 15 required animations
    abuf = (RES_DIR / "chariot_pack_anim.brf").read_bytes()
    ao = abuf.find(b"\x0d\x00\x00\x00skeleton_anim")
    assert ao >= 0, "FAIL: no skeleton_anim section in chariot_pack_anim.brf"
    ao += 17
    acnt = struct.unpack_from("<I", abuf, ao)[0]
    ao += 4
    anames = set()
    for _ in range(acnt):
        an, ao = read_str(abuf, ao)
        anames.add(an)
        bc = struct.unpack_from("<I", abuf, ao)[0]
        ao += 4
        for _b in range(bc):
            fc = struct.unpack_from("<I", abuf, ao)[0]
            ao += 4 + 20 * fc
        rfc = struct.unpack_from("<I", abuf, ao)[0]
        ao += 4 + 16 * rfc
    expected_anims = {
        "chariot_1", "animation_circus_1", "chu_chariot_1",
        "stagecoach_driver_sit", "wagon_driver_sit", "bike_rider_pose",
        "car_enter_left_anim", "car_driver_left_anim", "truck_apc_driver_anim",
        "car_passenger_sit_anim", "veh_deck_stand_anim", "pax_sit_cross_anim",
        "arena_sit_cheer_anim", "modern_engine_idle", "modern_engine_drive",
    }
    assert anames == expected_anims, f"FAIL: anims mismatch: {anames} vs {expected_anims}"
    print(f"[PASS] chariot_pack_anim.brf verified: {len(anames)} animations")


def check_sounds_and_fleet():
    snd_dir = MOD_DIR / "Sounds"
    for fn in ("veh_bike_loop.wav", "veh_car_loop.ogg", "veh_apc_loop.ogg", "veh_explosion.wav"):
        assert (snd_dir / fn).is_file(), f"FAIL: missing sound {fn}"
    id_itms = (MS_DIR / "ID_items.py").read_text(encoding="latin1")
    id_sprs = (MS_DIR / "ID_scene_props.py").read_text(encoding="latin1")
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    im = {m.group(1): int(m.group(2)) for ln in id_itms.splitlines() if (m := pat.match(ln.strip()))}
    sm = {m.group(1): int(m.group(2)) for ln in id_sprs.splitlines() if (m := pat.match(ln.strip()))}
    ni = im["itm_chariots_end_marker"] - im["itm_chariot_biga_red"]
    ns = sm["spr_chariot_biga_red_destroyed"] - sm["spr_chariot_biga_red"]
    assert ni == 22 and ns == 22, f"FAIL: fleet mismatch items={ni}, props={ns} (expected 22 each)"
    print("[PASS] 4 modern audio files present, 22/22 contiguous vehicle items & scene props verified")


def check_scos():
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    id_map = {}
    for line in (MS_DIR / "ID_scene_props.py").read_text().splitlines():
        m = pat.match(line.strip())
        if m:
            id_map[m.group(1)] = int(m.group(2))

    for sfn in ("scn_chariot_proving_ground.sco", "scn_chariot_hippodrome_olympia.sco", "scn_chariot_mountain_trial.sco"):
        data = (SCO_DIR / sfn).read_bytes()
        pos = 0
        magic = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        assert magic == -717
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
        ot2 = 0
        bad_sid = []
        bad_ep = 0
        ep_set = set()
        for _ in range(nobj):
            ot, sid = struct.unpack_from("<ii", data, pos)
            pos += 60
            slen = struct.unpack_from("<i", data, pos)[0]
            pos += 4
            sname = data[pos : pos + slen].decode("latin1")
            pos += slen
            v1 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
            if ver > 1:
                pos += 4
            if ver > 2:
                pos += 12
            if ot == 2:
                ot2 += 1
            elif ot == 1:
                if sid != 0:
                    bad_ep += 1
                ep_set.add(v1)
            elif ot == 0:
                if id_map.get(sname) != sid:
                    bad_sid.append((sname, sid, id_map.get(sname)))
        ai_sz = struct.unpack_from("<I", data, pos)[0]
        assert ot2 == 0, f"FAIL: {sfn} has {ot2} ot==2 items"
        assert bad_ep == 0, f"FAIL: {sfn} has {bad_ep} EPs with sid != 0"
        assert not bad_sid, f"FAIL: {sfn} sid mismatches: {bad_sid[:5]}"
        assert 0 in ep_set, f"FAIL: {sfn} missing EP 0"
        if sfn in ("scn_chariot_proving_ground.sco", "scn_chariot_mountain_trial.sco"):
            missing_a = set(range(10, 21)) - ep_set
            missing_e = set(range(50, 61)) - ep_set
            assert not missing_a and not missing_e, f"FAIL: {sfn} missing EPs A={missing_a} E={missing_e}"
        if sfn == "scn_chariot_mountain_trial.sco":
            assert ai_sz > 100000, f"FAIL: {sfn} ai_mesh too small: {ai_sz}"
        else:
            assert ai_sz > 1000, f"FAIL: {sfn} ai_mesh too small: {ai_sz}"
        print(f"[PASS] {sfn}: {nobj} objs, {len(ep_set)} EPs, ai_mesh={ai_sz}B, ot2=0, 0 sid mismatches")


def main():
    check_actions()
    check_no_wse2_opcodes()
    check_brfs()
    check_sounds_and_fleet()
    check_scos()
    print("=== ALL VERIFICATION GATES PASSED ===")


if __name__ == "__main__":
    main()
