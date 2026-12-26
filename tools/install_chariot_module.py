#!/usr/bin/env python3
"""
Modular, idempotent installer for the unified Warband 1.174 Chariot & Scene-Prop
Vehicle System into Alexander_test/module_system/.

All injected sections are strictly delimited with:
  # === CHARIOT SYSTEM BEGIN ===
  ...
  # === CHARIOT SYSTEM END ===
Re-running this script cleanly refreshes every section with zero duplication.
"""

import pathlib
import re

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
MOD_DIR = TOOLS_DIR.parent
MS_DIR = MOD_DIR / "module_system"

BEGIN = "# === CHARIOT SYSTEM BEGIN ==="
END = "# === CHARIOT SYSTEM END ==="


def strip_block(text: str, marker: str = "") -> str:
    b = f"{BEGIN}{marker}"
    e = f"{END}{marker}"
    pattern = re.escape(b) + r"(?=\r?\n).*?" + re.escape(e) + r"(?=\r?\n|$)\r?\n?"
    return re.sub(pattern, "", text, flags=re.S)


def read_ms(fn: str) -> str:
    return (MS_DIR / fn).read_text(encoding="latin1")


def write_ms(fn: str, text: str) -> None:
    data = text.encode("latin1")
    (MS_DIR / fn).write_bytes(data)


def insert_before_last_bracket(text: str, block: str) -> str:
    idx = text.rfind("]")
    assert idx >= 0, "Closing ']' not found"
    return text[:idx] + block + "\n" + text[idx:]


# ---------------------------------------------------------------------------
# 1. module_constants.py
# ---------------------------------------------------------------------------
CONSTANTS_BLOCK = f"""{BEGIN}
# Agent slots (collision-free range 60..70)
slot_agent_chariot_prop_instance = 60
slot_agent_chariot_passenger_of  = 61
slot_agent_chariot_seat_no       = 62
slot_agent_chariot_whip_until    = 63
slot_agent_race_waypoint         = 64
slot_agent_race_progress         = 65
slot_agent_race_lane_offset      = 66
slot_agent_ai_breakthrough_time  = 67
slot_agent_chariot_has_prop      = 68
slot_agent_chariot_hit_cooldown  = 69

# Scene prop slots (collision-free range 50..64)
slot_chariot_crash_timer         = 50
slot_chariot_moving_state        = 51
slot_chariot_attached_horse      = 52
slot_chariot_init_state          = 53
slot_chariot_has_scythes         = 54
slot_chariot_max_passengers      = 55
slot_chariot_passenger_1         = 56
slot_chariot_passenger_2         = 57
slot_chariot_passenger_3         = 58
slot_chariot_destroyed_prop_kind = 59
slot_cart_attached_agent         = 60
slot_ferry_speed                 = 61
slot_ferry_turn                  = 62
slot_ferry_helmsman              = 63
slot_chariot_driver_anim         = 64
slot_chariot_drive_sound         = 65
slot_chariot_seat_profile        = 66

# Seat profile enum
seat_profile_chariot     = 0
seat_profile_ox_wagon    = 1
seat_profile_zhanguo_chu = 2
seat_profile_stagecoach  = 3
seat_profile_west_wagon  = 4
seat_profile_motorcycle  = 5
seat_profile_sedan       = 6
seat_profile_jeep_pickup = 7
seat_profile_apc         = 8

# Passenger lower-body pose enum (returned by script_chariot_get_seat_offset in reg0)
pax_pose_deck_stand = 0
pax_pose_chair_sit  = 1
pax_pose_cross_sit  = 2

# Moving state enum
chariot_state_stopped  = 0
chariot_state_forward  = 1
chariot_state_backward = -1
chariot_state_disabled = -2

# Ranges for O(1) iteration across all 22 driveable vehicles
chariots_begin      = "itm_chariot_biga_red"
chariots_end        = "itm_chariots_end_marker"
chariot_props_begin = "spr_chariot_biga_red"
chariot_props_end   = "spr_chariot_biga_red_destroyed"

# Free-deck 1860 platform prop range
ferry_props_begin   = "spr_pw_ferry_boat"
ferry_props_end     = "spr_service_circus"

# Hitchable PF cart range
pw_carts_begin      = "spr_pw_cart_a"
pw_carts_end        = "spr_pw_ferry_boat"

# Chariot message colors (explicit hex - works in vanilla Native)
chr_color_alert = 0xFFFF4444
chr_color_warn  = 0xFFFFBB33
chr_color_good  = 0xFF44FF66
chr_color_info  = 0xFF88DDFF
chr_color_gold  = 0xFFFFDD44

# Looping sound flag (from header_sounds.py, so module_scripts.py stays self-contained)
chariot_sf_looping = 0x00000002
{END}"""


def patch_constants():
    txt = strip_block(read_ms("module_constants.py"))
    txt = txt.rstrip() + "\n\n" + CONSTANTS_BLOCK + "\n"
    write_ms("module_constants.py", txt)
    print("[OK] module_constants.py")


# ---------------------------------------------------------------------------
# 2. module_animations.py (IN-PLACE replacement - preserves actions.txt = 670!)
# ---------------------------------------------------------------------------
def patch_animations():
    txt = read_ms("module_animations.py")
    replacements = [
        (
            "unused_human_anim_87",
            '["arena_sit_cheer", 0, amf_priority_mount|amf_play, [3.5, "arena_sit_cheer_anim", 0, 104, arf_cyclic|arf_use_stand_progress]],',
        ),
        (
            "unused_human_anim_88",
            '["pax_sit_cross_legged", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [6.0, "pax_sit_cross_anim", 0, 38, arf_cyclic]],',
        ),
        (
            "unused_human_anim_89",
            '["veh_deck_stand", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [2.4, "veh_deck_stand_anim", 0, 11, arf_cyclic]],',
        ),
        (
            "unused_human_anim_90",
            '["truck_apc_driver", acf_enforce_lowerbody, (amf_priority_mount+5)|amf_keep, [4.0, "truck_apc_driver_anim", 0, 19, arf_cyclic]],',
        ),
        (
            "unused_human_anim_91",
            '["stagecoach_driver", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [8.0, "stagecoach_driver_sit", 0, 39, arf_cyclic]],',
        ),
        (
            "unused_human_anim_92",
            '["chu_chariot_rider", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [16.0, "chu_chariot_1", 0, 20, arf_cyclic]],',
        ),
        (
            "unused_human_anim_93",
            '["chariot_rider", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [16.0, "chariot_1", 0, 20, arf_cyclic]],',
        ),
        (
            "unused_human_anim_94",
            '["dismount_chariot", acf_enforce_all|acf_displace_position, amf_priority_fall_from_horse|amf_play|amf_accurate_body|amf_client_prediction, [1.1, "anim_human", horse_move+1103, horse_move+1145, arf_blend_in_1, 0, (-0.5,0,0)]],',
        ),
        (
            "unused_human_anim_95",
            '["circus_cheer", 0, amf_priority_mount|amf_play, [12.0, "animation_circus_1", 0, 360, arf_cyclic|arf_use_stand_progress]],',
        ),
        (
            "unused_human_anim_96",
            '["wagon_driver", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [8.0, "wagon_driver_sit", 0, 39, arf_cyclic]],',
        ),
        (
            "unused_human_anim_97",
            '["bike_rider", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [1.6, "bike_rider_pose", 0, 15, arf_cyclic]],',
        ),
        (
            "unused_human_anim_98",
            '["car_enter_left", acf_enforce_lowerbody, (amf_priority_mount+5)|amf_play|amf_continue_to_next, [0.85, "car_enter_left_anim", 0, 25, arf_blend_in_2]],',
        ),
        (
            "unused_human_anim_99",
            '["car_driver_left", acf_enforce_lowerbody, (amf_priority_mount+5)|amf_keep, [6.0, "car_driver_left_anim", 0, 19, arf_cyclic]],',
        ),
        (
            "unused_human_anim_100",
            '["car_passenger_sit", acf_enforce_lowerbody, amf_priority_mount|amf_keep, [8.0, "car_passenger_sit_anim", 0, 39, arf_cyclic]],',
        ),
        (
            "unused_horse_anim_1",
            '["modern_engine_idle", acf_enforce_lowerbody, (amf_priority_jump+2)|amf_keep, [0.32, "modern_engine_idle", 0, 19, arf_cyclic]],',
        ),
        (
            "unused_horse_anim_2",
            '["modern_engine_drive", acf_enforce_lowerbody, (amf_priority_jump+2)|amf_keep, [0.22, "modern_engine_drive", 0, 19, arf_cyclic]],',
        ),
    ]
    for slot_name, repl in replacements:
        anim_name = repl.split('"')[1]
        pat = rf'\["(?:{re.escape(slot_name)}|{re.escape(anim_name)})"[^\n]+\],'
        new_txt, n = re.subn(pat, repl, txt, count=1)
        assert n == 1, f"Failed to find slot {slot_name!r} / {anim_name!r} in module_animations.py"
        txt = new_txt
    write_ms("module_animations.py", txt)
    print(f"[OK] module_animations.py ({len(replacements)} in-place slots, 670 entries preserved)")


# ---------------------------------------------------------------------------
# 3. module_sounds.py (insert before sounds_end)
# ---------------------------------------------------------------------------
SOUNDS_BLOCK = f"""{BEGIN}
 ("chariot_roll", sf_priority_10|sf_vol_8, ["chariot_1.wav", "chariot_2.wav"]),
 ("chariot_blade_loop", sf_priority_10|sf_vol_9, ["chariot_blade_1.ogg", "chariot_blade_2.ogg"]),
 ("chariot_whip", sf_priority_10|sf_vol_10, ["chariot_whip.ogg"]),
 ("chariot_grind", sf_priority_10|sf_vol_10, ["chariot_grind_1.ogg", "chariot_grind_2.ogg", "chariot_grind_3.ogg", "chariot_grind_4.ogg", "chariot_grind_5.ogg"]),
 ("chariot_crash", sf_priority_12|sf_vol_12, ["chariot_crash_1.ogg", "chariot_crash_2.ogg"]),
 ("chariot_race_horn", sf_2d|sf_priority_15|sf_vol_12, ["chariot_race_start.ogg", "chariot_warhorn.ogg"]),
 ("veh_bike_loop", sf_priority_10|sf_vol_9, ["veh_bike_loop.wav"]),
 ("veh_car_loop", sf_priority_10|sf_vol_9, ["veh_car_loop.ogg"]),
 ("veh_apc_loop", sf_priority_10|sf_vol_10, ["veh_apc_loop.ogg"]),
 ("veh_explosion", sf_priority_12|sf_vol_12, ["veh_explosion.wav"]),
{END}
"""


def patch_sounds():
    txt = strip_block(read_ms("module_sounds.py"))
    anchor = ' ("sounds_end",'
    assert anchor in txt, "sounds_end not found in module_sounds.py"
    txt = txt.replace(anchor, SOUNDS_BLOCK + anchor, 1)
    write_ms("module_sounds.py", txt)
    print("[OK] module_sounds.py")


# ---------------------------------------------------------------------------
# 4. module_scene_props.py
# ---------------------------------------------------------------------------
def _make_active_chariot_prop(name, mesh, body, hp, scythes, max_pax, dead_spr, driver_anim, drive_snd, seat_profile):
    if seat_profile >= 5:
        hit_fx = """      (play_sound, "snd_shield_hit_metal_metal"),
      (particle_system_burst, "psys_dummy_smoke", pos1, 4),"""
    else:
        hit_fx = """      (play_sound, "snd_dummy_hit"),
      (particle_system_burst, "psys_dummy_smoke", pos1, 3),
      (particle_system_burst, "psys_dummy_straw", pos1, 8),"""
    return f"""  ("{name}", sokf_destructible|sokf_show_hit_point_bar|sokf_moveable|sokf_dynamic_physics|sokf_missiles_not_attached|spr_use_time(1), "{mesh}", "{body}", [
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":instance_no"),
      (scene_prop_set_hit_points, ":instance_no", {hp}),
      (set_fixed_point_multiplier, 1000),
      (position_set_x, pos10, 5000),
      (position_set_y, pos10, 15),
      (position_set_z, pos10, 0),
      (prop_instance_dynamics_set_properties, ":instance_no", pos10),
      (scene_prop_set_slot, ":instance_no", slot_chariot_attached_horse, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_moving_state, chariot_state_stopped),
      (scene_prop_set_slot, ":instance_no", slot_chariot_init_state, 0),
      (scene_prop_set_slot, ":instance_no", slot_chariot_has_scythes, {scythes}),
      (scene_prop_set_slot, ":instance_no", slot_chariot_max_passengers, {max_pax}),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_1, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_2, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_3, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_destroyed_prop_kind, "{dead_spr}"),
      (scene_prop_set_slot, ":instance_no", slot_chariot_crash_timer, 0),
      (scene_prop_set_slot, ":instance_no", slot_chariot_driver_anim, "{driver_anim}"),
      (scene_prop_set_slot, ":instance_no", slot_chariot_drive_sound, "{drive_snd}"),
      (scene_prop_set_slot, ":instance_no", slot_chariot_seat_profile, {seat_profile}),
    ]),
    (ti_on_scene_prop_hit, [
{hit_fx}
    ]),
    (ti_on_scene_prop_destroy, [
      (store_trigger_param_1, ":instance_no"),
      (call_script, "script_chariot_on_destruction", ":instance_no"),
    ]),
    (ti_on_scene_prop_use, [
      (store_trigger_param_1, ":user_agent"),
      (store_trigger_param_2, ":instance_no"),
      (call_script, "script_chariot_use_board_or_disembark", ":user_agent", ":instance_no"),
    ]),
  ]),"""


def _make_dead_chariot_prop(name, mesh, body):
    return f"""  ("{name}", sokf_moveable|sokf_dynamic_physics|sokf_missiles_not_attached, "{mesh}", "{body}", [
    (ti_on_scene_prop_hit, [
      (play_sound, "snd_dummy_hit"),
      (particle_system_burst, "psys_dummy_smoke", pos1, 3),
      (particle_system_burst, "psys_dummy_straw", pos1, 8),
    ]),
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":instance_no"),
      (set_fixed_point_multiplier, 1000),
      (position_set_x, pos10, 5000),
      (position_set_y, pos10, 15),
      (position_set_z, pos10, 0),
      (prop_instance_dynamics_set_properties, ":instance_no", pos10),
    ]),
  ]),"""


def _make_pw_cart_prop(name, mesh, body, max_pax=1):
    return f"""  ("{name}", sokf_moveable|spr_use_time(1), "{mesh}", "{body}", [
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":instance_no"),
      (scene_prop_set_slot, ":instance_no", slot_cart_attached_agent, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_max_passengers, {max_pax}),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_1, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_2, -1),
      (scene_prop_set_slot, ":instance_no", slot_chariot_passenger_3, -1),
    ]),
    (ti_on_scene_prop_use, [
      (store_trigger_param_1, ":user_agent"),
      (store_trigger_param_2, ":instance_no"),
      (call_script, "script_pw_cart_toggle_attach_or_board", ":user_agent", ":instance_no"),
    ]),
  ]),"""


def _make_ferry_prop(name, mesh, body):
    return f"""  ("{name}", sokf_moveable|spr_use_time(1), "{mesh}", "{body}", [
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":instance_no"),
      (scene_prop_set_slot, ":instance_no", slot_ferry_speed, 0),
      (scene_prop_set_slot, ":instance_no", slot_ferry_turn, 0),
      (scene_prop_set_slot, ":instance_no", slot_ferry_helmsman, -1),
    ]),
    (ti_on_scene_prop_use, [
      (store_trigger_param_1, ":user_agent"),
      (store_trigger_param_2, ":instance_no"),
      (call_script, "script_ferry_toggle_helm", ":user_agent", ":instance_no"),
    ]),
  ]),"""


ACTIVE_CHARIOTS = [
    # (prop_name, live_mesh, live_body, hp, scythes, max_pax, dead_prop_name, dead_mesh, dead_body, driver_anim, drive_snd, seat_profile_expr)
    ("chariot_biga_red",               "chr_biga_red_nohorse",              "bo_basic_chariot_unified_nohorse", 500,  0, 1, "chariot_biga_red_destroyed",               "chr_biga_red_destroyed",              "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_biga_blue",              "chr_biga_blue_nohorse",             "bo_basic_chariot_unified_nohorse", 500,  0, 1, "chariot_biga_blue_destroyed",              "chr_biga_blue_destroyed",             "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_quadriga_gold",          "chr_quadriga_gold_nohorse",         "bo_basic_chariot_unified_nohorse", 750,  0, 2, "chariot_quadriga_gold_destroyed",          "chr_quadriga_gold_destroyed",         "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_persian_scythed",        "chr_persian_scythed_nohorse",       "bo_basic_chariot_unified_nohorse", 600,  1, 1, "chariot_persian_scythed_destroyed",        "chr_persian_scythed_destroyed",       "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_heavy_scythed_quadriga", "chr_heavy_quadriga_nohorse",        "bo_basic_chariot_unified_nohorse", 900,  2, 2, "chariot_heavy_scythed_quadriga_destroyed", "chr_heavy_quadriga_destroyed",        "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_scythian_armored",       "chr_scythian_armored_nohorse",      "bo_basic_chariot_unified_nohorse", 750,  1, 1, "chariot_scythian_armored_destroyed",       "chr_scythian_armored_destroyed",      "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_celtic",                 "chr_celtic_nohorse",                "bo_basic_chariot_unified_nohorse", 550,  0, 1, "chariot_celtic_destroyed",                 "chr_celtic_destroyed",                "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("wagon_ox_heavy",                 "chr_ox_wagon_nohorse",              "bo_chr_ox_wagon_nohorse",          1100, 0, 3, "wagon_ox_heavy_destroyed",                 "chr_ox_wagon_destroyed",              "bo_chr_ox_wagon_destroyed",          "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_ox_wagon"),
    ("wagon_covered_caravan",          "chr_covered_wagon_nohorse",         "bo_chr_ox_wagon_nohorse",          1200, 0, 3, "wagon_covered_caravan_destroyed",          "chr_covered_wagon_destroyed",         "bo_chr_ox_wagon_destroyed",          "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_ox_wagon"),
    ("chariot_wd_spiked",              "chr_wd_spiked_nohorse",             "bo_basic_chariot_unified_nohorse", 650,  1, 1, "chariot_wd_spiked_destroyed",              "chr_wd_spiked_destroyed",             "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    ("chariot_wd_classic",             "chr_wd_classic_nohorse",            "bo_basic_chariot_unified_nohorse", 550,  0, 1, "chariot_wd_classic_destroyed",             "chr_wd_classic_destroyed",            "bo_basic_chariot_unified_destroyed", "anim_chariot_rider",  "snd_chariot_roll",  "seat_profile_chariot"),
    # Phase 2: CSK Chu + 1866/ACWR Horse-Drawn + DZB Modern (11 new vehicles)
    ("chariot_zhanguo_chu",            "chr_zhanguo_chu_nohorse",           "bo_chr_zhanguo_chu_nohorse",       700,  1, 2, "chariot_zhanguo_chu_destroyed",            "chr_zhanguo_chu_destroyed",           "bo_chr_zhanguo_chu_destroyed",       "anim_chu_chariot_rider", "snd_chariot_roll",  "seat_profile_zhanguo_chu"),
    ("coach_1866_stagecoach",          "chr_stagecoach_nohorse",            "bo_chr_stagecoach_nohorse",        1150, 0, 3, "coach_1866_stagecoach_destroyed",          "chr_stagecoach_destroyed",            "bo_chr_stagecoach_destroyed",        "anim_stagecoach_driver", "snd_chariot_roll",  "seat_profile_stagecoach"),
    ("wagon_1866_prisoner",            "chr_prisoner_wagon_nohorse",        "bo_chr_prisoner_wagon_nohorse",    1250, 0, 3, "wagon_1866_prisoner_destroyed",            "chr_prisoner_wagon_destroyed",        "bo_chr_prisoner_wagon_destroyed",    "anim_wagon_driver",   "snd_chariot_roll",  "seat_profile_west_wagon"),
    ("wagon_acwr_covered",             "chr_west_wagon_nohorse",            "bo_chr_west_wagon_nohorse",        1050, 0, 3, "wagon_acwr_covered_destroyed",             "chr_west_wagon_destroyed",            "bo_chr_west_wagon_destroyed",        "anim_wagon_driver",   "snd_chariot_roll",  "seat_profile_west_wagon"),
    ("wagon_acwr_supply",              "chr_supply_wagon_nohorse",          "bo_chr_supply_wagon_nohorse",      1000, 0, 3, "wagon_acwr_supply_destroyed",              "chr_supply_wagon_destroyed",          "bo_chr_supply_wagon_destroyed",      "anim_wagon_driver",   "snd_chariot_roll",  "seat_profile_west_wagon"),
    ("moto_harley_flames",             "chr_moto_harley_nohorse",           "bo_chr_moto_nohorse",              550,  0, 1, "moto_harley_flames_destroyed",             "chr_moto_harley_destroyed",           "bo_chr_moto_destroyed",              "anim_bike_rider",     "snd_veh_bike_loop", "seat_profile_motorcycle"),
    ("moto_bmw_panzer",                "chr_moto_panzer_nohorse",           "bo_chr_moto_nohorse",              620,  0, 1, "moto_bmw_panzer_destroyed",                "chr_moto_panzer_destroyed",           "bo_chr_moto_destroyed",              "anim_bike_rider",     "snd_veh_bike_loop", "seat_profile_motorcycle"),
    ("car_pontiac_gto",                "chr_car_gto_nohorse",               "bo_chr_car_sedan_nohorse",         1100, 0, 3, "car_pontiac_gto_destroyed",                "chr_car_gto_destroyed",               "bo_chr_car_sedan_destroyed",         "anim_car_enter_left", "snd_veh_car_loop",  "seat_profile_sedan"),
    ("car_jeep_military",              "chr_car_jeep_nohorse",              "bo_chr_car_jeep_nohorse",          1200, 0, 3, "car_jeep_military_destroyed",              "chr_car_jeep_destroyed",              "bo_chr_car_jeep_destroyed",          "anim_car_enter_left", "snd_veh_car_loop",  "seat_profile_jeep_pickup"),
    ("truck_pickup_raider",            "chr_truck_pickup_nohorse",          "bo_chr_car_pickup_nohorse",        1350, 0, 3, "truck_pickup_raider_destroyed",            "chr_truck_pickup_destroyed",          "bo_chr_car_pickup_destroyed",        "anim_car_enter_left", "snd_veh_car_loop",  "seat_profile_jeep_pickup"),
    ("apc_modern_wheeled",             "chr_apc_modern_nohorse",            "bo_chr_apc_nohorse",               2400, 0, 3, "apc_modern_wheeled_destroyed",             "chr_apc_modern_destroyed",            "bo_chr_apc_destroyed",               "anim_car_enter_left", "snd_veh_apc_loop",  "seat_profile_apc"),
]

_SEAT_PROFILE_INT = {
    "seat_profile_chariot": 0,
    "seat_profile_ox_wagon": 1,
    "seat_profile_zhanguo_chu": 2,
    "seat_profile_stagecoach": 3,
    "seat_profile_west_wagon": 4,
    "seat_profile_motorcycle": 5,
    "seat_profile_sedan": 6,
    "seat_profile_jeep_pickup": 7,
    "seat_profile_apc": 8,
}


def patch_scene_props():
    txt = strip_block(read_ms("module_scene_props.py"))
    lines = [BEGIN]
    # 1. Contiguous 22 active driveable vehicles
    for row in ACTIVE_CHARIOTS:
        lines.append(_make_active_chariot_prop(
            row[0], row[1], row[2], row[3], row[4], row[5], f"spr_{row[6]}",
            row[9], row[10], _SEAT_PROFILE_INT[row[11]],
        ))
    # 2. 22 matching destroyed wreckage props (first one marks chariot_props_end!)
    for row in ACTIVE_CHARIOTS:
        lines.append(_make_dead_chariot_prop(row[6], row[7], row[8]))
    # 3. 4 PF_1.0 interactive hitchable carts (contiguous pw_carts_begin..pw_carts_end)
    lines.append(_make_pw_cart_prop("pw_cart_a", "chr_pw_cart_a", "bo_chr_pw_cart_a", 1))
    lines.append(_make_pw_cart_prop("pw_cart_b", "chr_pw_cart_b", "bo_chr_pw_cart_b", 2))
    lines.append(_make_pw_cart_prop("pw_hand_cart", "chr_pw_hand_cart", "bo_chr_pw_hand_cart", 0))
    lines.append(_make_pw_cart_prop("pw_wheelbarrow", "chr_pw_wheelbarrow", "bo_chr_pw_wheelbarrow", 0))
    # 4. 2 Free-deck 1860 multi-passenger platforms (contiguous ferry_props_begin..ferry_props_end)
    lines.append(_make_ferry_prop("pw_ferry_boat", "chr_pw_ferry_boat", "bo_chr_pw_ferry_boat"))
    lines.append(_make_ferry_prop("wd_raft", "chr_wd_raft", "bo_chr_wd_raft"))
    # 5. 9 Classical Hippodrome & camp landmark props
    for pname in [
        "service_circus",
        "b_circussevulus_t4",
        "athenastatue01",
        "statue_postament",
        "nudemalestatueposea",
        "urn02",
        "scythian_wagon",
        "winery_wine_cart_loaded",
        "winery_wine_cart_empty",
    ]:
        lines.append(f'  ("{pname}", 0, "{pname}", "bo_{pname}", []),')
    lines.append(END)
    z0ad_anchor = "# === 0AD SA30 PROPS BEGIN ==="
    if z0ad_anchor in txt:
        idx = txt.index(z0ad_anchor)
        txt = txt[:idx] + "\n".join(lines) + "\n\n" + txt[idx:]
    else:
        txt = insert_before_last_bracket(txt, "\n".join(lines) + "\n")
    write_ms("module_scene_props.py", txt)
    print(f"[OK] module_scene_props.py ({len(ACTIVE_CHARIOTS)*2 + 15} props registered)")


# ---------------------------------------------------------------------------
# 5. module_items.py (insert before ccoop_new_items_end)
# ---------------------------------------------------------------------------
CHARIOT_ITEMS = [
    ("chariot_biga_red",               "Biga Russata (Red Chariot)",         '[("chr_horse_biga_red",0)]',              "spr_chariot_biga_red",               75000,  220, 10, 52, 42, 80, 105),
    ("chariot_biga_blue",              "Biga Veneta (Blue Chariot)",         '[("chr_horse_biga_blue",0)]',             "spr_chariot_biga_blue",              75000,  220, 10, 52, 42, 80, 105),
    ("chariot_quadriga_gold",          "Currus Triumphalis (Gold Quadriga)", '[("chr_horse_quadriga_gold",0)]',         "spr_chariot_quadriga_gold",          150000, 320, 18, 54, 38, 100, 105),
    ("chariot_persian_scythed",        "Persian Scythed Biga",               '[("chr_horse_persian_scythed",0),("chr_icon_persian_scythed",ixmesh_inventory)]',   "spr_chariot_persian_scythed",        95000,  260, 18, 50, 38, 95, 105),
    ("chariot_heavy_scythed_quadriga", "Gaugamela Heavy Scythed Quadriga",   '[("chr_horse_heavy_quadriga",0),("chr_icon_heavy_quadriga",ixmesh_inventory)]',     "spr_chariot_heavy_scythed_quadriga", 180000, 420, 26, 48, 34, 120, 105),
    ("chariot_scythian_armored",       "Scythian Armored Scythed Chariot",   '[("chr_horse_scythian_armored",0),("chr_icon_scythian_armored",ixmesh_inventory)]', "spr_chariot_scythian_armored",       115000, 300, 22, 49, 36, 100, 105),
    ("chariot_celtic",                 "Celtic War Chariot",                 '[("chr_horse_celtic",0),("chr_icon_celtic",ixmesh_inventory)]',                       "spr_chariot_celtic",                 80000,  230, 12, 53, 44, 82, 105),
    ("wagon_ox_heavy",                 "Heavy Ox War Wagon",                 '[("chr_ox_team_heavy",0),("chr_icon_ox_wagon",ixmesh_inventory)]',                    "spr_wagon_ox_heavy",                 65000,  500, 24, 30, 24, 90, 100),
    ("wagon_covered_caravan",          "Covered Caravan Tent Wagon",         '[("chr_cow_team_caravan",0),("chr_icon_covered_wagon",ixmesh_inventory)]',          "spr_wagon_covered_caravan",          70000,  480, 20, 28, 22, 85, 100),
    ("chariot_wd_spiked",              "Spiked-Wheel War Chariot",           '[("chr_horse_wd_dest",0)]',               "spr_chariot_wd_spiked",              110000, 280, 20, 50, 38, 98, 105),
    ("chariot_wd_classic",             "Classic Lion Chariot",               '[("chr_horse_wd_pali",0)]',               "spr_chariot_wd_classic",             85000,  240, 14, 52, 42, 85, 105),
    # Phase 2: 11 new vehicles (strictly same order as ACTIVE_CHARIOTS!)
    ("chariot_zhanguo_chu",            "Chu 3-Horse War Chariot",            '[("chr_horse_zhanguo_chu",0)]',           "spr_chariot_zhanguo_chu",            135000, 320, 20, 52, 40, 98, 105),
    ("coach_1866_stagecoach",          "1866 Four-Horse Stagecoach",         '[("chr_horse_west_pair",0)]',             "spr_coach_1866_stagecoach",          125000, 460, 20, 45, 30, 110, 100),
    ("wagon_1866_prisoner",            "1866 Two-Horse Prisoner Wagon",      '[("chr_horse_west_pair",0)]',             "spr_wagon_1866_prisoner",            110000, 480, 26, 38, 28, 96, 100),
    ("wagon_acwr_covered",             "ACWR Covered Supply Wagon",          '[("chr_horse_west_pair",0)]',             "spr_wagon_acwr_covered",             90000,  420, 18, 40, 28, 90, 100),
    ("wagon_acwr_supply",              "ACWR Flatbed Supply Wagon",          '[("chr_horse_west_pair",0)]',             "spr_wagon_acwr_supply",              85000,  400, 18, 42, 30, 92, 100),
    ("moto_harley_flames",             "Harley Flames Heavy Motorcycle",     '[("chr_horse_modern_engine",0)]',         "spr_moto_harley_flames",             140000, 340, 22, 68, 52, 85, 100),
    ("moto_bmw_panzer",                "Panzer Bounty Heavy Motorcycle",     '[("chr_horse_modern_engine",0)]',         "spr_moto_bmw_panzer",                155000, 380, 26, 65, 54, 92, 100),
    ("car_pontiac_gto",                "1970 Pontiac GTO Muscle Car",        '[("chr_horse_modern_engine",0)]',         "spr_car_pontiac_gto",                210000, 520, 32, 72, 46, 135, 100),
    ("car_jeep_military",              "Military Open-Top Jeep",             '[("chr_horse_modern_engine",0)]',         "spr_car_jeep_military",              220000, 560, 34, 60, 48, 130, 100),
    ("truck_pickup_raider",            "Raider Pickup Truck",                '[("chr_horse_modern_engine",0)]',         "spr_truck_pickup_raider",            230000, 620, 36, 58, 44, 145, 100),
    ("apc_modern_wheeled",             "Modern Wheeled APC",                 '[("chr_horse_modern_engine",0)]',         "spr_apc_modern_wheeled",             350000, 1200, 55, 50, 36, 200, 100),
]


def patch_items():
    txt = strip_block(read_ms("module_items.py"))
    lines = [BEGIN]
    for iid, name, meshes, _spr, price, hp, armor, spd, man, chg, scale in CHARIOT_ITEMS:
        lines.append(
            f'["{iid}", "{name}", {meshes}, itp_type_horse, 0,\n'
            f' {price}, abundance(0)|hit_points({hp})|body_armor({armor})|difficulty(0)|horse_speed({spd})|horse_maneuver({man})|horse_charge({chg})|horse_scale({scale}), imodbits_horse_basic, [], []],'
        )
    lines.append('["chariots_end_marker", "Chariots End", [("sumpter_horse",0)], 0, 0, 1, 0, 0],')
    lines.append(END + "\n")
    anchor = '["ccoop_new_items_end",'
    assert anchor in txt, "ccoop_new_items_end not found in module_items.py"
    txt = txt.replace(anchor, "\n".join(lines) + anchor, 1)
    write_ms("module_items.py", txt)
    print(f"[OK] module_items.py ({len(CHARIOT_ITEMS)} vehicle items, no ti_on_init_item/itp_merchandise)")


# ---------------------------------------------------------------------------
# 6. module_troops.py
# ---------------------------------------------------------------------------
TROOPS_BLOCK = f"""{BEGIN}
  ["persian_scythed_charioteer", "Persian Scythed Charioteer", "Persian Scythed Charioteers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse, 0, 0, fac_kingdom_6,
   [itm_sword_medieval_a, itm_javelin, itm_tab_shield_round_b, itm_lamellar_armor, itm_khergit_guard_helmet, itm_nomad_boots, itm_chariot_heavy_scythed_quadriga],
   def_attrib|level(22), wp_one_handed(110)|wp_polearm(100)|wp_throwing(120)|wp_archery(100),
   knows_riding_6|knows_ironflesh_3|knows_power_strike_3|knows_power_throw_4,
   khergit_face_young_1, khergit_face_older_2],

  ["persian_chariot_archer", "Immortal Chariot Archer", "Immortal Chariot Archers",
   tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged, 0, 0, fac_kingdom_6,
   [itm_khergit_bow, itm_khergit_arrows, itm_khergit_arrows, itm_sword_medieval_a, itm_lamellar_armor, itm_khergit_guard_helmet, itm_nomad_boots],
   def_attrib|level(18), wp_one_handed(90)|wp_archery(150)|wp_throwing(110),
   knows_ironflesh_2|knows_power_draw_5|knows_horse_archery_5|knows_athletics_3,
   khergit_face_young_1, khergit_face_older_2],

  ["hellenic_royal_charioteer", "Hellenic Royal Charioteer", "Hellenic Royal Charioteers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse, 0, 0, fac_kingdom_1,
   [itm_sword_medieval_a, itm_spear, itm_javelin, itm_tab_shield_round_c, itm_mail_shirt, itm_vaegir_spiked_helmet, itm_leather_boots, itm_chariot_quadriga_gold],
   def_attrib|level(22), wp_one_handed(115)|wp_polearm(115)|wp_throwing(125)|wp_archery(95),
   knows_riding_6|knows_ironflesh_3|knows_power_strike_3|knows_power_throw_4,
   swadian_face_young_1, swadian_face_older_2],

  ["hellenic_chariot_javelineer", "Hellenic Chariot Javelineer", "Hellenic Chariot Javelineers",
   tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged, 0, 0, fac_kingdom_1,
   [itm_jarid, itm_javelin, itm_spear, itm_tab_shield_round_b, itm_leather_jerkin, itm_leather_cap, itm_leather_boots],
   def_attrib|level(16), wp_one_handed(90)|wp_polearm(95)|wp_throwing(145)|wp_archery(110),
   knows_ironflesh_2|knows_power_throw_5|knows_horse_archery_4|knows_athletics_3,
   swadian_face_young_1, swadian_face_older_2],

  ["celtic_war_charioteer", "Celtic War Charioteer", "Celtic War Charioteers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_kingdom_4,
   [itm_sword_medieval_a, itm_javelin, itm_tab_shield_round_b, itm_leather_jerkin, itm_nordic_helmet, itm_hide_boots, itm_chariot_celtic],
   def_attrib|level(18), wp_one_handed(110)|wp_throwing(130),
   knows_riding_5|knows_ironflesh_2|knows_power_strike_3|knows_power_throw_4,
   nord_face_young_1, nord_face_older_2],

  ["spiked_war_charioteer", "Spiked-Wheel Charioteer", "Spiked-Wheel Charioteers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse, 0, 0, fac_kingdom_2,
   [itm_sword_medieval_a, itm_javelin, itm_tab_shield_round_c, itm_mail_shirt, itm_vaegir_spiked_helmet, itm_leather_boots, itm_chariot_wd_spiked],
   def_attrib|level(20), wp_one_handed(115)|wp_throwing(120),
   knows_riding_6|knows_ironflesh_3|knows_power_strike_3,
   vaegir_face_young_1, vaegir_face_older_2],

  ["ox_war_wagon_commander", "Ox War Wagon Commander", "Ox War Wagon Commanders",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_kingdom_1,
   [itm_spear, itm_sword_medieval_a, itm_tab_shield_round_c, itm_mail_shirt, itm_nordic_helmet, itm_leather_boots, itm_wagon_ox_heavy],
   def_attrib|level(18), wp_one_handed(100)|wp_polearm(100),
   knows_riding_4|knows_ironflesh_3|knows_power_strike_2,
   swadian_face_young_1, swadian_face_older_2],

  ["hippodrome_auriga_1", "Auriga Russata (Red)", "Aurigae Russatae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_red_tunic, itm_leather_cap, itm_wrapping_boots, itm_chariot_biga_red],
   def_attrib|level(16), wp(90), knows_riding_6, swadian_face_young_1, swadian_face_older_2],

  ["hippodrome_auriga_2", "Auriga Veneta (Blue)", "Aurigae Venetae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_blue_tunic, itm_leather_cap, itm_wrapping_boots, itm_chariot_biga_blue],
   def_attrib|level(16), wp(90), knows_riding_6, swadian_face_young_1, swadian_face_older_2],

  ["hippodrome_auriga_3", "Auriga Prasina (Green)", "Aurigae Prasinae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_green_tunic, itm_leather_cap, itm_wrapping_boots, itm_chariot_celtic],
   def_attrib|level(16), wp(90), knows_riding_5, nord_face_young_1, nord_face_older_2],

  ["hippodrome_auriga_4", "Auriga Albata (White)", "Aurigae Albatae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_linen_tunic, itm_woolen_cap, itm_wrapping_boots, itm_chariot_wd_classic],
   def_attrib|level(16), wp(90), knows_riding_5, vaegir_face_young_1, vaegir_face_older_2],

  ["hippodrome_auriga_5", "Auriga Aurata (Gold)", "Aurigae Auratae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_tunic_with_green_cape, itm_leather_cap, itm_sarranid_boots_a, itm_chariot_quadriga_gold],
   def_attrib|level(17), wp(95), knows_riding_6, khergit_face_young_1, khergit_face_older_2],

  ["hippodrome_auriga_6", "Auriga Purpurea (Persia)", "Aurigae Purpureae",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_commoners,
   [itm_sarranid_cloth_robe, itm_khergit_guard_helmet, itm_nomad_boots, itm_chariot_persian_scythed],
   def_attrib|level(17), wp(95), knows_riding_6, khergit_face_young_1, khergit_face_older_2],

  ["chu_warring_states_charioteer", "Chu Warring States Charioteer", "Chu Warring States Charioteers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse, 0, 0, fac_kingdom_6,
   [itm_glaive, itm_khergit_bow, itm_khergit_arrows, itm_lamellar_armor, itm_khergit_guard_helmet, itm_nomad_boots, itm_chariot_zhanguo_chu],
   def_attrib|level(22), wp_polearm(130)|wp_archery(125)|wp_one_handed(100),
   knows_riding_6|knows_ironflesh_3|knows_power_strike_3|knows_power_draw_4,
   khergit_face_young_1, khergit_face_older_2],

  ["western_stagecoach_driver", "Western Stagecoach Driver", "Western Stagecoach Drivers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_kingdom_1,
   [itm_light_crossbow, itm_bolts, itm_sword_medieval_a, itm_leather_jacket, itm_leather_boots, itm_coach_1866_stagecoach],
   def_attrib|level(18), wp_crossbow(125)|wp_one_handed(100),
   knows_riding_5|knows_ironflesh_2|knows_power_strike_2,
   swadian_face_young_1, swadian_face_older_2],

  ["wasteland_raider_driver", "Wasteland Raider Driver", "Wasteland Raider Drivers",
   tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse, 0, 0, fac_kingdom_4,
   [itm_light_crossbow, itm_bolts, itm_sword_medieval_a, itm_leather_jacket, itm_black_hood, itm_leather_boots, itm_car_pontiac_gto],
   def_attrib|level(20), wp_crossbow(135)|wp_one_handed(110),
   knows_riding_6|knows_ironflesh_3|knows_power_strike_3,
   nord_face_young_1, nord_face_older_2],
{END}"""


def patch_troops():
    txt = strip_block(read_ms("module_troops.py"))
    # Find the ']' right before upgrade(...)
    m = re.search(r'\n\]\s*\n+upgrade', txt)
    if m:
        idx = m.start() + 1
        txt = txt[:idx] + TROOPS_BLOCK + "\n" + txt[idx:]
    else:
        txt = insert_before_last_bracket(txt, TROOPS_BLOCK)
    write_ms("module_troops.py", txt)
    print("[OK] module_troops.py (16 vehicle troops)")


# ---------------------------------------------------------------------------
# 7. module_scripts.py
# ---------------------------------------------------------------------------
SCRIPTS_BLOCK = f"""{BEGIN}

# script_chariot_item_to_prop (O(1) range mapping across all 22 vehicles)
# Input:  arg1 = item_id
# Output: reg0 = spr_chariot_* kind or -1
("chariot_item_to_prop", [
  (store_script_param, ":item_id", 1),
  (assign, reg0, -1),
  (try_begin),
    (is_between, ":item_id", chariots_begin, chariots_end),
    (store_sub, ":ofs", ":item_id", chariots_begin),
    (store_add, reg0, chariot_props_begin, ":ofs"),
  (try_end),
]),

# script_chariot_get_seat_offset
# Input:  arg1 = seat_profile, arg2 = seat_no (1..3)
# Output: pos12 = local offset in cm (requires fixed_point_multiplier=100),
#         reg0 = passenger pose (0=deck_stand, 1=chair_sit, 2=cross_sit)
("chariot_get_seat_offset", [
  (store_script_param, ":profile", 1),
  (store_script_param, ":seat", 2),
  (init_position, pos12),
  (assign, reg0, pax_pose_deck_stand),
  (try_begin),
    (eq, ":profile", seat_profile_ox_wagon),
    (assign, reg0, pax_pose_cross_sit),
    (try_begin),
      (eq, ":seat", 1),
      (position_set_x, pos12, 45), (position_set_y, pos12, -245), (position_set_z, pos12, 95),
    (else_try),
      (eq, ":seat", 2),
      (position_set_x, pos12, -45), (position_set_y, pos12, -245), (position_set_z, pos12, 95),
    (else_try),
      (position_set_x, pos12, 0), (position_set_y, pos12, -345), (position_set_z, pos12, 95),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_zhanguo_chu),
    (assign, reg0, pax_pose_deck_stand),
    (try_begin),
      (eq, ":seat", 1),
      (position_set_x, pos12, 46), (position_set_y, pos12, -275), (position_set_z, pos12, 95),
    (else_try),
      (eq, ":seat", 2),
      (position_set_x, pos12, -46), (position_set_y, pos12, -275), (position_set_z, pos12, 95),
    (else_try),
      (position_set_x, pos12, 0), (position_set_y, pos12, -320), (position_set_z, pos12, 95),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_stagecoach),
    (assign, reg0, pax_pose_chair_sit),
    (try_begin),
      (eq, ":seat", 1),
      (position_set_x, pos12, 44), (position_set_y, pos12, -236), (position_set_z, pos12, 202),
    (else_try),
      (eq, ":seat", 2),
      (position_set_x, pos12, 38), (position_set_y, pos12, -385), (position_set_z, pos12, 120),
    (else_try),
      (position_set_x, pos12, -38), (position_set_y, pos12, -385), (position_set_z, pos12, 120),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_west_wagon),
    (try_begin),
      (eq, ":seat", 1),
      (assign, reg0, pax_pose_chair_sit),
      (position_set_x, pos12, 42), (position_set_y, pos12, -250), (position_set_z, pos12, 110),
    (else_try),
      (eq, ":seat", 2),
      (assign, reg0, pax_pose_cross_sit),
      (position_set_x, pos12, 40), (position_set_y, pos12, -365), (position_set_z, pos12, 104),
    (else_try),
      (assign, reg0, pax_pose_cross_sit),
      (position_set_x, pos12, -40), (position_set_y, pos12, -365), (position_set_z, pos12, 104),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_motorcycle),
    (assign, reg0, pax_pose_chair_sit),
    (position_set_x, pos12, 0), (position_set_y, pos12, -118), (position_set_z, pos12, 52),
  (else_try),
    (eq, ":profile", seat_profile_sedan),
    (assign, reg0, pax_pose_chair_sit),
    (try_begin),
      (eq, ":seat", 1),
      (position_set_x, pos12, 44), (position_set_y, pos12, -65), (position_set_z, pos12, 46),
    (else_try),
      (eq, ":seat", 2),
      (position_set_x, pos12, 42), (position_set_y, pos12, -145), (position_set_z, pos12, 46),
    (else_try),
      (position_set_x, pos12, -42), (position_set_y, pos12, -145), (position_set_z, pos12, 46),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_jeep_pickup),
    (try_begin),
      (eq, ":seat", 1),
      (assign, reg0, pax_pose_chair_sit),
      (position_set_x, pos12, 46), (position_set_y, pos12, -72), (position_set_z, pos12, 52),
    (else_try),
      (eq, ":seat", 2),
      (assign, reg0, pax_pose_deck_stand),
      (position_set_x, pos12, 42), (position_set_y, pos12, -215), (position_set_z, pos12, 74),
    (else_try),
      (assign, reg0, pax_pose_deck_stand),
      (position_set_x, pos12, -42), (position_set_y, pos12, -215), (position_set_z, pos12, 74),
    (try_end),
  (else_try),
    (eq, ":profile", seat_profile_apc),
    (try_begin),
      (eq, ":seat", 1),
      (assign, reg0, pax_pose_chair_sit),
      (position_set_x, pos12, 46), (position_set_y, pos12, -72), (position_set_z, pos12, 56),
    (else_try),
      (eq, ":seat", 2),
      (assign, reg0, pax_pose_deck_stand),
      (position_set_x, pos12, 42), (position_set_y, pos12, -185), (position_set_z, pos12, 145),
    (else_try),
      (assign, reg0, pax_pose_deck_stand),
      (position_set_x, pos12, -42), (position_set_y, pos12, -185), (position_set_z, pos12, 145),
    (try_end),
  (else_try),
    # Default seat_profile_chariot
    (assign, reg0, pax_pose_deck_stand),
    (try_begin),
      (eq, ":seat", 1),
      (position_set_x, pos12, 34), (position_set_y, pos12, -185), (position_set_z, pos12, 68),
    (else_try),
      (eq, ":seat", 2),
      (position_set_x, pos12, -34), (position_set_y, pos12, -185), (position_set_z, pos12, 68),
    (else_try),
      (position_set_x, pos12, 0), (position_set_y, pos12, -210), (position_set_z, pos12, 68),
    (try_end),
  (try_end),
]),

# script_init_chariot_item_for_horse
# Safe core attachment script (prevents double-spawning even if prop instance == 0)
("init_chariot_item_for_horse", [
  (store_script_param, ":horse", 1),
  (store_script_param, ":prop_kind", 2),
  (try_begin),
    (gt, ":prop_kind", -1),
    (agent_is_active, ":horse"),
    (agent_is_alive, ":horse"),
    (neg|agent_is_human, ":horse"),
    (agent_slot_eq, ":horse", slot_agent_chariot_has_prop, 0),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos10, ":horse"),
    (set_spawn_position, pos10),
    (spawn_scene_prop, ":prop_kind"),
    (assign, ":instance", reg0),
    (prop_instance_is_valid, ":instance"),
    (agent_set_attached_scene_prop, ":horse", ":instance"),
    (agent_set_slot, ":horse", slot_agent_chariot_prop_instance, ":instance"),
    (agent_set_slot, ":horse", slot_agent_chariot_has_prop, 1),
    (scene_prop_set_slot, ":instance", slot_chariot_attached_horse, ":horse"),
    (scene_prop_set_slot, ":instance", slot_chariot_init_state, 1),
    (scene_prop_get_slot, ":s_prof", ":instance", slot_chariot_seat_profile),
    (try_begin),
      (ge, ":s_prof", 5),
      (agent_set_stand_animation, ":horse", "anim_modern_engine_idle"),
      (agent_set_animation, ":horse", "anim_modern_engine_idle", 0),
    (try_end),
  (try_end),
]),

# script_init_chariot_item (called from ti_on_init_item on horse items)
("init_chariot_item", [
  (store_script_param, ":prop_kind", 1),
  (store_trigger_param_1, ":agent"),
  (try_begin),
    (agent_is_active, ":agent"),
    (try_begin),
      (agent_is_human, ":agent"),
      (agent_get_horse, ":horse", ":agent"),
    (else_try),
      (assign, ":horse", ":agent"),
    (try_end),
    (agent_is_active, ":horse"),
    (call_script, "script_init_chariot_item_for_horse", ":horse", ":prop_kind"),
  (try_end),
]),

# script_ensure_horse_chariot_prop (safety net called on ti_on_agent_spawn)
("ensure_horse_chariot_prop", [
  (store_script_param, ":agent", 1),
  (try_begin),
    (agent_is_active, ":agent"),
    (agent_is_alive, ":agent"),
    (try_begin),
      (agent_is_human, ":agent"),
      (agent_get_horse, ":horse", ":agent"),
    (else_try),
      (assign, ":horse", ":agent"),
    (try_end),
    (agent_is_active, ":horse"),
    (agent_is_alive, ":horse"),
    (neg|agent_is_human, ":horse"),
    (agent_slot_eq, ":horse", slot_agent_chariot_has_prop, 0),
    (agent_get_item_id, ":item_id", ":horse"),
    (is_between, ":item_id", chariots_begin, chariots_end),
    (call_script, "script_chariot_item_to_prop", ":item_id"),
    (assign, ":prop_kind", reg0),
    (gt, ":prop_kind", -1),
    (call_script, "script_init_chariot_item_for_horse", ":horse", ":prop_kind"),
  (try_end),
]),

# script_chariot_board_passenger
# Input:  arg1 = agent_id (human on foot), arg2 = chariot_prop_instance
# Output: reg0 = 1 if boarded, 0 otherwise
("chariot_board_passenger", [
  (store_script_param, ":passenger", 1),
  (store_script_param, ":instance", 2),
  (assign, reg0, 0),
  (try_begin),
    (agent_is_active, ":passenger"),
    (agent_is_alive, ":passenger"),
    (agent_is_human, ":passenger"),
    (agent_get_horse, ":cur_h", ":passenger"),
    (lt, ":cur_h", 0),
    (prop_instance_is_valid, ":instance"),
    (scene_prop_get_slot, ":horse", ":instance", slot_chariot_attached_horse),
    (gt, ":horse", -1),
    (agent_is_active, ":horse"),
    (agent_is_alive, ":horse"),
    (neg|agent_slot_ge, ":passenger", slot_agent_chariot_passenger_of, 1),
    (scene_prop_get_slot, ":max_pax", ":instance", slot_chariot_max_passengers),
    (assign, ":seat_found", 0),
    (try_begin),
      (ge, ":max_pax", 1),
      (scene_prop_slot_eq, ":instance", slot_chariot_passenger_1, -1),
      (assign, ":seat_found", 1),
      (scene_prop_set_slot, ":instance", slot_chariot_passenger_1, ":passenger"),
    (else_try),
      (ge, ":max_pax", 2),
      (scene_prop_slot_eq, ":instance", slot_chariot_passenger_2, -1),
      (assign, ":seat_found", 2),
      (scene_prop_set_slot, ":instance", slot_chariot_passenger_2, ":passenger"),
    (else_try),
      (ge, ":max_pax", 3),
      (scene_prop_slot_eq, ":instance", slot_chariot_passenger_3, -1),
      (assign, ":seat_found", 3),
      (scene_prop_set_slot, ":instance", slot_chariot_passenger_3, ":passenger"),
    (try_end),
    (gt, ":seat_found", 0),
    # Store (instance + 1) so instance #0 is distinguishable from empty 0!
    (store_add, ":inst_encoded", ":instance", 1),
    (agent_set_slot, ":passenger", slot_agent_chariot_passenger_of, ":inst_encoded"),
    (agent_set_slot, ":passenger", slot_agent_chariot_seat_no, ":seat_found"),
    (agent_set_no_dynamics, ":passenger", 1),
    (scene_prop_get_slot, ":seat_prof", ":instance", slot_chariot_seat_profile),
    (call_script, "script_chariot_get_seat_offset", ":seat_prof", ":seat_found"),
    (try_begin),
      (eq, reg0, pax_pose_chair_sit),
      (agent_set_animation, ":passenger", "anim_car_passenger_sit"),
    (else_try),
      (eq, reg0, pax_pose_cross_sit),
      (agent_set_animation, ":passenger", "anim_pax_sit_cross_legged"),
    (else_try),
      (agent_set_animation, ":passenger", "anim_veh_deck_stand"),
    (try_end),
    (assign, reg0, 1),
    (try_begin),
      (neg|agent_is_non_player, ":passenger"),
      (assign, reg1, ":seat_found"),
      (display_message, "@Boarded vehicle passenger seat #{{reg1}}. [N] to disembark.", chr_color_good),
    (try_end),
  (try_end),
]),

# script_chariot_disembark_passenger (LOS wall-safe door check + move BEFORE restoring dynamics)
("chariot_disembark_passenger", [
  (store_script_param, ":passenger", 1),
  (try_begin),
    (agent_is_active, ":passenger"),
    (agent_get_slot, ":inst_encoded", ":passenger", slot_agent_chariot_passenger_of),
    (ge, ":inst_encoded", 1),
    (store_sub, ":instance", ":inst_encoded", 1),
    (agent_get_slot, ":seat_no", ":passenger", slot_agent_chariot_seat_no),
    (agent_set_slot, ":passenger", slot_agent_chariot_passenger_of, 0),
    (agent_set_slot, ":passenger", slot_agent_chariot_seat_no, 0),
    (assign, ":dis_prof", 0),
    (try_begin),
      (prop_instance_is_valid, ":instance"),
      (scene_prop_get_slot, ":dis_prof", ":instance", slot_chariot_seat_profile),
      (try_begin),
        (eq, ":seat_no", 1),
        (scene_prop_set_slot, ":instance", slot_chariot_passenger_1, -1),
      (else_try),
        (eq, ":seat_no", 2),
        (scene_prop_set_slot, ":instance", slot_chariot_passenger_2, -1),
      (else_try),
        (eq, ":seat_no", 3),
        (scene_prop_set_slot, ":instance", slot_chariot_passenger_3, -1),
      (try_end),
      (scene_prop_get_slot, ":horse", ":instance", slot_chariot_attached_horse),
      (try_begin),
        (gt, ":horse", -1),
        (agent_is_active, ":horse"),
        (set_fixed_point_multiplier, 100),
        (agent_get_position, pos10, ":horse"),
        (copy_position, pos13, pos10),
        (position_move_z, pos13, 80),
        (try_begin),
          (ge, ":dis_prof", 5),
          (assign, ":y_exit", -40),
        (else_try),
          (assign, ":y_exit", -210),
        (try_end),
        (try_begin),
          (this_or_next|eq, ":seat_no", 2),
          (eq, ":seat_no", 3),
          (assign, ":x_exit", -155),
        (else_try),
          (assign, ":x_exit", 155),
        (try_end),
        (init_position, pos12),
        (position_set_x, pos12, ":x_exit"),
        (position_set_y, pos12, ":y_exit"),
        (position_set_z, pos12, 80),
        (position_transform_position_to_parent, pos14, pos10, pos12),
        (try_begin),
          (position_has_line_of_sight_to_position, pos13, pos14),
          (copy_position, pos11, pos14),
        (else_try),
          (store_sub, ":x_alt", 0, ":x_exit"),
          (position_set_x, pos12, ":x_alt"),
          (position_transform_position_to_parent, pos14, pos10, pos12),
          (try_begin),
            (position_has_line_of_sight_to_position, pos13, pos14),
            (copy_position, pos11, pos14),
          (else_try),
            (position_set_x, pos12, 0),
            (position_set_y, pos12, -370),
            (position_set_z, pos12, 80),
            (position_transform_position_to_parent, pos11, pos10, pos12),
          (try_end),
        (try_end),
        (position_set_z_to_ground_level, pos11),
        (agent_set_position, ":passenger", pos11),
      (try_end),
    (try_end),
    (agent_set_no_dynamics, ":passenger", 0),
    (try_begin),
      (agent_is_alive, ":passenger"),
      (agent_set_animation, ":passenger", "anim_dismount_chariot", 0),
      (neg|agent_is_non_player, ":passenger"),
      (display_message, "@Disembarked vehicle.", chr_color_info),
    (try_end),
  (try_end),
]),

# script_chariot_use_board_or_disembark (F key via ti_on_scene_prop_use)
("chariot_use_board_or_disembark", [
  (store_script_param, ":user_agent", 1),
  (store_script_param, ":instance", 2),
  (try_begin),
    (agent_is_active, ":user_agent"),
    (agent_is_alive, ":user_agent"),
    (agent_is_human, ":user_agent"),
    (try_begin),
      (agent_slot_ge, ":user_agent", slot_agent_chariot_passenger_of, 1),
      (call_script, "script_chariot_disembark_passenger", ":user_agent"),
    (else_try),
      (call_script, "script_chariot_board_passenger", ":user_agent", ":instance"),
      (try_begin),
        (eq, reg0, 0),
        (neg|agent_is_non_player, ":user_agent"),
        (display_message, "@Cannot board (no free passenger seat or mounted).", chr_color_warn),
      (try_end),
    (try_end),
  (try_end),
]),

# script_sync_chariot_passengers (called every frame 0, 0, 0)
("sync_chariot_passengers", [
  (set_fixed_point_multiplier, 100),
  (try_for_range, ":prop_kind", chariot_props_begin, chariot_props_end),
    (scene_prop_get_num_instances, ":cnt", ":prop_kind"),
    (gt, ":cnt", 0),
    (try_for_range, ":idx", 0, ":cnt"),
      (scene_prop_get_instance, ":inst", ":prop_kind", ":idx"),
      (prop_instance_is_valid, ":inst"),
      (scene_prop_get_slot, ":horse", ":inst", slot_chariot_attached_horse),
      (assign, ":valid_horse", 0),
      (try_begin),
        (gt, ":horse", -1),
        (agent_is_active, ":horse"),
        (agent_is_alive, ":horse"),
        (assign, ":valid_horse", 1),
        (agent_get_position, pos10, ":horse"),
      (try_end),
      (scene_prop_get_slot, ":seat_prof", ":inst", slot_chariot_seat_profile),
      (try_for_range, ":seat", 1, 4),
        (store_add, ":slot_id", slot_chariot_passenger_1, ":seat"),
        (val_sub, ":slot_id", 1),
        (scene_prop_get_slot, ":pax", ":inst", ":slot_id"),
        (gt, ":pax", -1),
        (try_begin),
          (eq, ":valid_horse", 1),
          (agent_is_active, ":pax"),
          (agent_is_alive, ":pax"),
          (call_script, "script_chariot_get_seat_offset", ":seat_prof", ":seat"),
          (position_transform_position_to_parent, pos11, pos10, pos12),
          (agent_set_position, ":pax", pos11),
        (else_try),
          (call_script, "script_chariot_disembark_passenger", ":pax"),
        (try_end),
      (try_end),
    (try_end),
  (try_end),
]),

# script_check_chariots_crashed
# Checks if chariot_inst is within 395 cm of any other chariot or wreckage prop
("check_chariots_crashed", [
  (store_script_param, ":chariot_instance", 1),
  (set_fixed_point_multiplier, 1000),
  (store_mission_timer_a, ":cur_timer"),
  (scene_prop_get_slot, ":last_crash", ":chariot_instance", slot_chariot_crash_timer),
  (assign, ":crash_prop_kind", -1),
  (store_sub, ":elapsed", ":cur_timer", ":last_crash"),
  (try_begin),
    (gt, ":elapsed", 2),
    (init_position, pos21),
    (prop_instance_get_position, pos21, ":chariot_instance"),
    (try_for_range, ":prop_kind", chariot_props_begin, chariot_props_end),
      (eq, ":crash_prop_kind", -1),
      (scene_prop_get_num_instances, ":num_props", ":prop_kind"),
      (ge, ":num_props", 1),
      (try_for_range, ":dummy", 0, ":num_props"),
        (eq, ":crash_prop_kind", -1),
        (scene_prop_get_instance, ":other_inst", ":prop_kind", ":dummy"),
        (prop_instance_is_valid, ":other_inst"),
        (neq, ":other_inst", ":chariot_instance"),
        (init_position, pos22),
        (prop_instance_get_position, pos22, ":other_inst"),
        (get_distance_between_positions, ":distance", pos21, pos22),
        (lt, ":distance", 395),
        (assign, ":crash_prop_kind", ":prop_kind"),
        (scene_prop_set_slot, ":chariot_instance", slot_chariot_crash_timer, ":cur_timer"),
      (try_end),
    (try_end),
  (try_end),
  (assign, reg0, ":crash_prop_kind"),
]),

# script_chariot_tick_physics_and_wheels (called every 0.20s)
("chariot_tick_physics_and_wheels", [
  (set_fixed_point_multiplier, 1000),
  (store_mission_timer_a, ":now_sec"),
  (try_for_range, ":prop_kind", chariot_props_begin, chariot_props_end),
    (scene_prop_get_num_instances, ":number_chariots", ":prop_kind"),
    (ge, ":number_chariots", 1),
    (try_for_range, ":dummy", 0, ":number_chariots"),
      (scene_prop_get_instance, ":inst", ":prop_kind", ":dummy"),
      (prop_instance_is_valid, ":inst"),
      (neg|scene_prop_slot_eq, ":inst", slot_chariot_moving_state, chariot_state_disabled),
      (scene_prop_get_slot, ":horse", ":inst", slot_chariot_attached_horse),
      (try_begin),
        (gt, ":horse", -1),
        (agent_is_active, ":horse"),
        (agent_is_alive, ":horse"),
        # Expire whip sprint boost if past deadline
        (agent_get_slot, ":whip_end", ":horse", slot_agent_chariot_whip_until),
        (try_begin),
          (gt, ":whip_end", 0),
          (ge, ":now_sec", ":whip_end"),
          (agent_set_slot, ":horse", slot_agent_chariot_whip_until, 0),
          (agent_set_horse_speed_factor, ":horse", 100),
        (try_end),
        (init_position, pos10),
        (agent_get_speed, pos10, ":horse"),
        (position_get_x, ":vx", pos10),
        (position_get_y, ":vy", pos10),
        (agent_get_rider, ":rider", ":horse"),
        (scene_prop_get_slot, ":drv_anim", ":inst", slot_chariot_driver_anim),
        (scene_prop_get_slot, ":drive_snd", ":inst", slot_chariot_drive_sound),
        (scene_prop_get_slot, ":seat_prof", ":inst", slot_chariot_seat_profile),
        # Init & maintain driver animation + track player vehicle horse
        (try_begin),
          (gt, ":rider", -1),
          (agent_is_active, ":rider"),
          (agent_is_alive, ":rider"),
          (agent_is_human, ":rider"),
          (assign, ":target_drv_anim", ":drv_anim"),
          (try_begin),
            (eq, ":drv_anim", "anim_car_enter_left"),
            (try_begin),
              (ge, ":seat_prof", seat_profile_jeep_pickup),
              (assign, ":target_drv_anim", "anim_truck_apc_driver"),
            (else_try),
              (assign, ":target_drv_anim", "anim_car_driver_left"),
            (try_end),
          (try_end),
          (try_begin),
            (scene_prop_slot_eq, ":inst", slot_chariot_init_state, 1),
            (agent_set_animation, ":rider", ":target_drv_anim"),
            (scene_prop_set_slot, ":inst", slot_chariot_init_state, 2),
          (else_try),
            (scene_prop_slot_eq, ":inst", slot_chariot_init_state, 2),
            (agent_get_animation, ":cur_drv", ":rider", 0),
            (neq, ":cur_drv", ":target_drv_anim"),
            (agent_set_animation, ":rider", ":target_drv_anim"),
          (try_end),
          (try_begin),
            (neg|agent_is_non_player, ":rider"),
            (assign, "$g_player_chariot_horse", ":horse"),
          (try_end),
        (try_end),
        # Keep co-passengers locked in upstream lower-body pose (stand/chair/cross-legged)
        (try_for_range, ":seat", 1, 4),
          (store_add, ":slot_id", slot_chariot_passenger_1, ":seat"),
          (val_sub, ":slot_id", 1),
          (scene_prop_get_slot, ":pax", ":inst", ":slot_id"),
          (gt, ":pax", -1),
          (agent_is_active, ":pax"),
          (agent_is_alive, ":pax"),
          (call_script, "script_chariot_get_seat_offset", ":seat_prof", ":seat"),
          (assign, ":want_anim", "anim_veh_deck_stand"),
          (try_begin),
            (eq, reg0, pax_pose_chair_sit),
            (assign, ":want_anim", "anim_car_passenger_sit"),
          (else_try),
            (eq, reg0, pax_pose_cross_sit),
            (assign, ":want_anim", "anim_pax_sit_cross_legged"),
          (try_end),
          (agent_get_animation, ":cur_anim", ":pax", 0),
          (neq, ":cur_anim", ":want_anim"),
          (agent_set_animation, ":pax", ":want_anim"),
        (try_end),
        # Check chariot-vs-chariot collisions at speed
        (try_begin),
          (this_or_next|gt, ":vy", 2500),
          (gt, ":vx", 2500),
          (call_script, "script_check_chariots_crashed", ":inst"),
          (gt, reg0, -1),
          (store_div, ":dmg_max", ":vy", 700),
          (val_max, ":dmg_max", 8),
          (store_random_in_range, ":damage", 3, ":dmg_max"),
          (assign, ":attacker", ":rider"),
          (try_begin),
            (lt, ":attacker", 0),
            (assign, ":attacker", ":horse"),
          (try_end),
          (prop_instance_receive_damage, ":inst", ":attacker", ":damage"),
          (prop_instance_get_position, pos47, ":inst"),
          (particle_system_burst, "psys_dummy_smoke_big", pos47, 4),
          (particle_system_burst, "psys_dummy_straw_big", pos47, 10),
          (play_sound_at_position, "snd_chariot_grind", pos47),
          (try_begin),
            (gt, ":rider", -1),
            (agent_is_active, ":rider"),
            (neg|agent_is_non_player, ":rider"),
            (assign, reg10, ":damage"),
            (display_message, "@Chariot collision! Hull damage: {{reg10}}", chr_color_warn),
          (try_end),
        (try_end),
        # Dynamic wheel spin animation (speed-scaled period 420..1800 ms) + modern high-freq engine vibration
        (assign, ":abs_vx", ":vx"),
        (val_abs, ":abs_vx"),
        (try_begin),
          (this_or_next|gt, ":vy", 150),
          (gt, ":abs_vx", 150),
          (assign, ":spd_abs", ":vy"),
          (val_abs, ":spd_abs"),
          (val_max, ":spd_abs", ":abs_vx"),
          (val_max, ":spd_abs", 1000),
          (store_div, ":period", 6500000, ":spd_abs"),
          (val_clamp, ":period", 420, 1801),
          (try_begin),
            (neg|scene_prop_slot_eq, ":inst", slot_chariot_moving_state, chariot_state_forward),
            (scene_prop_set_slot, ":inst", slot_chariot_moving_state, chariot_state_forward),
            (prop_instance_play_sound, ":inst", ":drive_snd", chariot_sf_looping),
          (try_end),
          (prop_instance_deform_in_cycle_loop, ":inst", 17, 1, ":period"),
          (try_begin),
            (ge, ":seat_prof", 5),
            (agent_get_animation, ":h_anim", ":horse", 0),
            (neq, ":h_anim", "anim_modern_engine_drive"),
            (agent_set_animation, ":horse", "anim_modern_engine_drive", 0),
          (try_end),
        (else_try),
          (lt, ":vy", -150),
          (try_begin),
            (neg|scene_prop_slot_eq, ":inst", slot_chariot_moving_state, chariot_state_backward),
            (scene_prop_set_slot, ":inst", slot_chariot_moving_state, chariot_state_backward),
            (prop_instance_play_sound, ":inst", ":drive_snd", chariot_sf_looping),
          (try_end),
          (prop_instance_deform_in_cycle_loop, ":inst", 1, 17, 1600),
          (try_begin),
            (ge, ":seat_prof", 5),
            (agent_get_animation, ":h_anim", ":horse", 0),
            (neq, ":h_anim", "anim_modern_engine_drive"),
            (agent_set_animation, ":horse", "anim_modern_engine_drive", 0),
          (try_end),
        (else_try),
          (try_begin),
            (neg|scene_prop_slot_eq, ":inst", slot_chariot_moving_state, chariot_state_stopped),
            (scene_prop_set_slot, ":inst", slot_chariot_moving_state, chariot_state_stopped),
            (prop_instance_stop_sound, ":inst"),
            (prop_instance_deform_in_cycle_loop, ":inst", 0, 0, 1),
          (try_end),
          (try_begin),
            (ge, ":seat_prof", 5),
            (agent_get_animation, ":h_anim", ":horse", 0),
            (neq, ":h_anim", "anim_modern_engine_idle"),
            (agent_set_animation, ":horse", "anim_modern_engine_idle", 0),
          (try_end),
        (try_end),
      (else_try),
        # Horse dead: disable wheel spin & stop sound + eject passengers safely
        (scene_prop_set_slot, ":inst", slot_chariot_moving_state, chariot_state_disabled),
        (prop_instance_stop_sound, ":inst"),
        (prop_instance_deform_in_cycle_loop, ":inst", 0, 0, 1),
        (try_for_range, ":seat", 1, 4),
          (store_add, ":slot_id", slot_chariot_passenger_1, ":seat"),
          (val_sub, ":slot_id", 1),
          (scene_prop_get_slot, ":pax", ":inst", ":slot_id"),
          (gt, ":pax", -1),
          (call_script, "script_chariot_disembark_passenger", ":pax"),
        (try_end),
      (try_end),
    (try_end),
  (try_end),
]),

# script_chariot_trample_and_scythe_damage (called every 0.10s)
("chariot_trample_and_scythe_damage", [
  (store_mission_timer_a_msec, ":now_ms"),
  (try_for_range, ":prop_kind", chariot_props_begin, chariot_props_end),
    (scene_prop_get_num_instances, ":cnt", ":prop_kind"),
    (gt, ":cnt", 0),
    (try_for_range, ":idx", 0, ":cnt"),
      (scene_prop_get_instance, ":inst", ":prop_kind", ":idx"),
      (prop_instance_is_valid, ":inst"),
      (scene_prop_get_slot, ":horse", ":inst", slot_chariot_attached_horse),
      (gt, ":horse", -1),
      (agent_is_active, ":horse"),
      (agent_is_alive, ":horse"),
      (set_fixed_point_multiplier, 1000),
      (agent_get_speed, pos10, ":horse"),
      (position_get_y, ":vy", pos10),
      (gt, ":vy", 3200),
      (agent_get_rider, ":driver", ":horse"),
      (gt, ":driver", -1),
      (agent_is_active, ":driver"),
      (agent_is_alive, ":driver"),
      (agent_get_team, ":drv_team", ":driver"),
      (scene_prop_get_slot, ":scythe_tier", ":inst", slot_chariot_has_scythes),
      (scene_prop_get_slot, ":ram_prof", ":inst", slot_chariot_seat_profile),
      (assign, ":blade_reach", 215),
      (try_begin),
        (eq, ":scythe_tier", 2),
        (assign, ":blade_reach", 255),
      (try_end),
      (set_fixed_point_multiplier, 100),
      (agent_get_position, pos20, ":horse"),
      (try_for_agents, ":target"),
        (agent_is_active, ":target"),
        (agent_is_alive, ":target"),
        (neq, ":target", ":horse"),
        (neq, ":target", ":driver"),
        (agent_get_team, ":tgt_team", ":target"),
        (neq, ":tgt_team", ":drv_team"),
        (neg|agent_slot_ge, ":target", slot_agent_chariot_passenger_of, 1),
        (agent_get_slot, ":cd", ":target", slot_agent_chariot_hit_cooldown),
        (ge, ":now_ms", ":cd"),
        (agent_get_position, pos21, ":target"),
        (get_distance_between_positions, ":d", pos20, pos21),
        (lt, ":d", 320),
        (position_transform_position_to_local, pos22, pos20, pos21),
        (position_get_x, ":lx", pos22),
        (position_get_y, ":ly", pos22),
        (assign, ":abs_lx", ":lx"),
        (val_abs, ":abs_lx"),
        (try_begin),
          # Lateral scythed / spiked axle blades zone
          (ge, ":scythe_tier", 1),
          (is_between, ":abs_lx", 90, ":blade_reach"),
          (is_between, ":ly", -270, -130),
          (store_div, ":dmg", ":vy", 160),
          (val_clamp, ":dmg", 35, 96),
          (try_begin),
            (eq, ":scythe_tier", 2),
            (val_mul, ":dmg", 5),
            (val_div, ":dmg", 4),
          (try_end),
          (agent_deliver_damage_to_agent, ":driver", ":target", ":dmg", "itm_sword_medieval_a"),
          (store_add, ":next_cd", ":now_ms", 900),
          (agent_set_slot, ":target", slot_agent_chariot_hit_cooldown, ":next_cd"),
          (particle_system_burst, "psys_game_blood_2", pos21, 18),
          (play_sound_at_position, "snd_chariot_blade_loop", pos21),
        (else_try),
          # Modern heavy bumper ramming (cars, pickup, APC)
          (ge, ":ram_prof", 6),
          (lt, ":abs_lx", 135),
          (is_between, ":ly", -120, 250),
          (agent_is_human, ":target"),
          (try_begin),
            (eq, ":ram_prof", seat_profile_apc),
            (store_div, ":dmg", ":vy", 120),
            (val_clamp, ":dmg", 32, 96),
          (else_try),
            (store_div, ":dmg", ":vy", 180),
            (val_clamp, ":dmg", 18, 69),
          (try_end),
          (agent_deliver_damage_to_agent, ":driver", ":target", ":dmg", "itm_practice_sword"),
          (store_add, ":next_cd", ":now_ms", 900),
          (agent_set_slot, ":target", slot_agent_chariot_hit_cooldown, ":next_cd"),
          (play_sound_at_position, "snd_shield_hit_metal_metal", pos21),
          (try_begin),
            (agent_is_alive, ":target"),
            (agent_set_animation, ":target", "anim_strike_fall_back_rise", 0),
          (try_end),
        (else_try),
          # Front / under-chassis trample & knockdown
          (lt, ":abs_lx", 105),
          (is_between, ":ly", -240, 150),
          (agent_is_human, ":target"),
          (store_div, ":dmg", ":vy", 380),
          (val_clamp, ":dmg", 8, 36),
          (agent_deliver_damage_to_agent, ":driver", ":target", ":dmg", "itm_practice_sword"),
          (store_add, ":next_cd", ":now_ms", 1100),
          (agent_set_slot, ":target", slot_agent_chariot_hit_cooldown, ":next_cd"),
          (try_begin),
            (agent_is_alive, ":target"),
            (agent_set_animation, ":target", "anim_strike_fall_back_rise", 0),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
  (try_end),
]),

# script_chariot_ai_tactics (called every 1.50s)
# Keeps AI chariots charging past enemy lines instead of stalling in melee + auto-crews foot archers
("chariot_ai_tactics", [
  (set_fixed_point_multiplier, 100),
  (try_for_range, ":prop_kind", chariot_props_begin, chariot_props_end),
    (scene_prop_get_num_instances, ":cnt", ":prop_kind"),
    (gt, ":cnt", 0),
    (try_for_range, ":idx", 0, ":cnt"),
      (scene_prop_get_instance, ":inst", ":prop_kind", ":idx"),
      (prop_instance_is_valid, ":inst"),
      (scene_prop_get_slot, ":horse", ":inst", slot_chariot_attached_horse),
      (gt, ":horse", -1),
      (agent_is_active, ":horse"),
      (agent_is_alive, ":horse"),
      (agent_get_rider, ":driver", ":horse"),
      (gt, ":driver", -1),
      (agent_is_active, ":driver"),
      (agent_is_alive, ":driver"),
      (agent_is_non_player, ":driver"),
      (agent_get_team, ":my_team", ":driver"),
      # 1. Auto-crew nearby unassigned friendly chariot archer/javelineer into empty seat
      (scene_prop_get_slot, ":max_pax", ":inst", slot_chariot_max_passengers),
      (assign, ":has_free", 0),
      (try_begin),
        (ge, ":max_pax", 1),
        (scene_prop_slot_eq, ":inst", slot_chariot_passenger_1, -1),
        (assign, ":has_free", 1),
      (else_try),
        (ge, ":max_pax", 2),
        (scene_prop_slot_eq, ":inst", slot_chariot_passenger_2, -1),
        (assign, ":has_free", 1),
      (try_end),
      (try_begin),
        (eq, ":has_free", 1),
        (agent_get_position, pos30, ":horse"),
        (try_for_agents, ":cand"),
          (eq, ":has_free", 1),
          (agent_is_active, ":cand"),
          (agent_is_alive, ":cand"),
          (agent_is_human, ":cand"),
          (agent_is_non_player, ":cand"),
          (agent_get_team, ":ct", ":cand"),
          (eq, ":ct", ":my_team"),
          (agent_get_horse, ":ch", ":cand"),
          (lt, ":ch", 0),
          (neg|agent_slot_ge, ":cand", slot_agent_chariot_passenger_of, 1),
          (agent_get_troop_id, ":ctr", ":cand"),
          (this_or_next|eq, ":ctr", "trp_persian_chariot_archer"),
          (eq, ":ctr", "trp_hellenic_chariot_javelineer"),
          (agent_get_position, pos31, ":cand"),
          (get_distance_between_positions, ":cd", pos30, pos31),
          (lt, ":cd", 1800),
          (call_script, "script_chariot_board_passenger", ":cand", ":inst"),
          (assign, ":has_free", 0),
        (try_end),
      (try_end),
      # 2. Pass-through breakthrough target 25m past nearest enemy
      (agent_get_position, pos30, ":driver"),
      (assign, ":best_enemy", -1),
      (assign, ":best_dist", 999999),
      (try_for_agents, ":en"),
        (agent_is_active, ":en"),
        (agent_is_alive, ":en"),
        (agent_is_human, ":en"),
        (agent_get_team, ":et", ":en"),
        (neq, ":et", ":my_team"),
        (agent_get_position, pos31, ":en"),
        (get_distance_between_positions, ":ed", pos30, pos31),
        (lt, ":ed", ":best_dist"),
        (assign, ":best_dist", ":ed"),
        (assign, ":best_enemy", ":en"),
      (try_end),
      (try_begin),
        (gt, ":best_enemy", -1),
        (lt, ":best_dist", 9000),
        (agent_get_position, pos32, ":best_enemy"),
        (position_copy_rotation, pos32, pos30),
        (position_move_y, pos32, 2500),
        (agent_set_scripted_destination, ":driver", pos32),
      (try_end),
    (try_end),
  (try_end),
]),

# script_chariot_on_destruction
("chariot_on_destruction", [
  (store_script_param, ":inst", 1),
  (prop_instance_stop_sound, ":inst"),
  (prop_instance_deform_in_cycle_loop, ":inst", 0, 0, 1),
  (prop_instance_get_position, pos40, ":inst"),
  (scene_prop_get_slot, ":dead_prof", ":inst", slot_chariot_seat_profile),
  (try_begin),
    (ge, ":dead_prof", 5),
    (play_sound_at_position, "snd_veh_explosion", pos40),
    (particle_system_burst, "psys_torch_fire", pos40, 35),
    (particle_system_burst, "psys_dummy_smoke_big", pos40, 70),
  (else_try),
    (play_sound_at_position, "snd_chariot_crash", pos40),
    (particle_system_burst, "psys_dummy_smoke_big", pos40, 60),
    (particle_system_burst, "psys_dummy_straw_big", pos40, 60),
  (try_end),
  # Safely eject all passengers BEFORE horse dies
  (try_for_range, ":seat", 1, 4),
    (store_add, ":slot_id", slot_chariot_passenger_1, ":seat"),
    (val_sub, ":slot_id", 1),
    (scene_prop_get_slot, ":pax", ":inst", ":slot_id"),
    (gt, ":pax", -1),
    (call_script, "script_chariot_disembark_passenger", ":pax"),
  (try_end),
  (scene_prop_get_slot, ":dead_prop_kind", ":inst", slot_chariot_destroyed_prop_kind),
  (scene_prop_get_slot, ":horse", ":inst", slot_chariot_attached_horse),
  (scene_prop_set_slot, ":inst", slot_chariot_moving_state, chariot_state_disabled),
  (try_begin),
    (gt, ":horse", -1),
    (agent_is_active, ":horse"),
    (agent_set_attached_scene_prop, ":horse", -1),
    (agent_set_slot, ":horse", slot_agent_chariot_has_prop, 0),
    (agent_get_rider, ":rider", ":horse"),
    (try_begin),
      (gt, ":rider", -1),
      (agent_is_active, ":rider"),
      (agent_is_alive, ":rider"),
      (agent_get_troop_id, ":troop", ":rider"),
      (str_store_troop_name, s35, ":troop"),
      (try_begin),
        (ge, ":dead_prof", 5),
        (display_message, "@{{s35}}'s vehicle exploded!", chr_color_alert),
      (else_try),
        (display_message, "@{{s35}}'s chariot broke apart!", chr_color_alert),
      (try_end),
      (try_begin),
        (neg|agent_is_non_player, ":rider"),
        (assign, "$g_player_chariot_horse", -1),
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (mission_cam_set_screen_color, 0x99660000),
        (mission_cam_animate_to_screen_color, 0x00000000, 1200),
      (try_end),
    (try_end),
    (try_begin),
      (agent_is_alive, ":horse"),
      (agent_deliver_damage_to_agent, ":horse", ":horse", 2000, "itm_practice_sword"),
    (try_end),
  (try_end),
  (try_begin),
    (gt, ":dead_prop_kind", 0),
    (set_fixed_point_multiplier, 100),
    (prop_instance_get_position, pos47, ":inst"),
    (position_set_z_to_ground_level, pos47),
    (set_spawn_position, pos47),
    (spawn_scene_prop, ":dead_prop_kind"),
  (try_end),
]),

# script_pw_cart_toggle_attach_or_board (PF_1.0 hitch/unhitch + 1860 drop)
("pw_cart_toggle_attach_or_board", [
  (store_script_param, ":user_agent", 1),
  (store_script_param, ":cart_inst", 2),
  (try_begin),
    (agent_is_active, ":user_agent"),
    (agent_is_alive, ":user_agent"),
    (agent_is_human, ":user_agent"),
    (scene_prop_get_slot, ":cur_carrier", ":cart_inst", slot_cart_attached_agent),
    (agent_get_horse, ":horse", ":user_agent"),
    (assign, ":carrier", ":user_agent"),
    (try_begin),
      (gt, ":horse", -1),
      (agent_is_active, ":horse"),
      (assign, ":carrier", ":horse"),
    (try_end),
    (try_begin),
      # Already attached to this user/horse -> detach cleanly with 1860 ground settle!
      (eq, ":cur_carrier", ":carrier"),
      (agent_set_attached_scene_prop, ":carrier", -1),
      (scene_prop_set_slot, ":cart_inst", slot_cart_attached_agent, -1),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_position, pos15, ":cart_inst"),
      (position_set_z_to_ground_level, pos15),
      (prop_instance_animate_to_position, ":cart_inst", pos15, 25),
      (neg|agent_is_non_player, ":user_agent"),
      (display_message, "@Unhitched cart.", chr_color_info),
    (else_try),
      # Free cart -> attach to user/horse
      (eq, ":cur_carrier", -1),
      (agent_get_attached_scene_prop, ":existing_prop", ":carrier"),
      (eq, ":existing_prop", -1),
      (agent_set_attached_scene_prop, ":carrier", ":cart_inst"),
      (scene_prop_set_slot, ":cart_inst", slot_cart_attached_agent, ":carrier"),
      (neg|agent_is_non_player, ":user_agent"),
      (display_message, "@Hitched cart! Press [F] on it again to unhitch.", chr_color_good),
    (else_try),
      (neg|agent_is_non_player, ":user_agent"),
      (display_message, "@Cart is already hitched (or you already pull a vehicle).", chr_color_warn),
    (try_end),
  (try_end),
]),

# script_ferry_toggle_helm (PF_1.0 1860 free-deck steerable multi-passenger platform)
("ferry_toggle_helm", [
  (store_script_param, ":user_agent", 1),
  (store_script_param, ":ferry_inst", 2),
  (try_begin),
    (agent_is_active, ":user_agent"),
    (agent_is_alive, ":user_agent"),
    (scene_prop_get_slot, ":helm", ":ferry_inst", slot_ferry_helmsman),
    (try_begin),
      (eq, ":helm", ":user_agent"),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_helmsman, -1),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_speed, 0),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_turn, 0),
      (display_message, "@Released platform helm.", chr_color_info),
    (else_try),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_helmsman, ":user_agent"),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_speed, 0),
      (scene_prop_set_slot, ":ferry_inst", slot_ferry_turn, 0),
      (display_message, "@Taking helm! Stand on deck and use Arrow Keys (Up/Down speed, Left/Right steer). Press [F] to release.", chr_color_good),
    (try_end),
  (try_end),
]),

# script_tick_free_deck_platforms (called every 0.10s)
("tick_free_deck_platforms", [
  (set_fixed_point_multiplier, 100),
  (try_for_range, ":prop_kind", ferry_props_begin, ferry_props_end),
    (scene_prop_get_num_instances, ":cnt", ":prop_kind"),
    (gt, ":cnt", 0),
    (try_for_range, ":idx", 0, ":cnt"),
      (scene_prop_get_instance, ":inst", ":prop_kind", ":idx"),
      (prop_instance_is_valid, ":inst"),
      (scene_prop_get_slot, ":spd", ":inst", slot_ferry_speed),
      (scene_prop_get_slot, ":trn", ":inst", slot_ferry_turn),
      (this_or_next|neq, ":spd", 0),
      (neq, ":trn", 0),
      (prop_instance_get_position, pos50, ":inst"),
      (try_begin),
        (neq, ":trn", 0),
        (store_mul, ":ang", ":trn", 2),
        (position_rotate_z, pos50, ":ang"),
      (try_end),
      (try_begin),
        (neq, ":spd", 0),
        (store_mul, ":dist", ":spd", 28),
        (position_move_y, pos50, ":dist"),
      (try_end),
      (prop_instance_animate_to_position, ":inst", pos50, 10),
    (try_end),
  (try_end),
]),

{END}"""


def patch_scripts():
    txt = strip_block(read_ms("module_scripts.py"))
    txt = insert_before_last_bracket(txt, SCRIPTS_BLOCK)
    write_ms("module_scripts.py", txt)
    print("[OK] module_scripts.py (11 vehicle scripts)")


# ---------------------------------------------------------------------------
# 8. module_scenes.py
# ---------------------------------------------------------------------------
SCENES_BLOCK = f"""{BEGIN}
  ("chariot_proving_ground", sf_generate, "none", "none", (0,0), (240,240), -100,
   "0x0000000030000500000691a400003efe00004b34000059be", [], [], "outer_terrain_plain"),
  ("chariot_hippodrome_olympia", sf_generate, "none", "none", (0,0), (120,120), -100,
   "0x000000003000050000046d1b0000189f00002a8380006d91", [], [], "outer_terrain_plain"),
  ("chariot_mountain_trial", sf_generate, "none", "none", (0,0), (100,100), -100,
   "0x000000012002a0b20004992700006e54000007fe00001fd2", [], [], "outer_terrain_steppe"),
{END}"""


def patch_scenes():
    txt = strip_block(read_ms("module_scenes.py"))
    txt = insert_before_last_bracket(txt, SCENES_BLOCK)
    write_ms("module_scenes.py", txt)
    print("[OK] module_scenes.py (3 dedicated test scenes)")


# ---------------------------------------------------------------------------
# 9. module_mission_templates.py
# ---------------------------------------------------------------------------
COMMON_TRIGGERS_BLOCK = f"""{BEGIN}_COMMON
common_chariot_triggers = [
  (ti_before_mission_start, 0, 0, [], [
    (assign, "$g_player_chariot_horse", -1),
    (assign, "$g_chariot_cam_enabled", 0),
  ]),
  (ti_on_agent_spawn, 0, 0, [], [
    (store_trigger_param_1, ":agent_no"),
    (call_script, "script_ensure_horse_chariot_prop", ":agent_no"),
  ]),
  (ti_on_agent_mount, 0, 0, [], [
    (store_trigger_param_1, ":rider"),
    (store_trigger_param_2, ":horse"),
    (agent_is_active, ":rider"),
    (agent_is_alive, ":rider"),
    (agent_is_active, ":horse"),
    (agent_get_item_id, ":item_id", ":horse"),
    (is_between, ":item_id", chariots_begin, chariots_end),
    (call_script, "script_ensure_horse_chariot_prop", ":horse"),
    (agent_get_slot, ":inst", ":horse", slot_agent_chariot_prop_instance),
    (assign, ":drv_anim", "anim_chariot_rider"),
    (assign, ":mnt_prof", 0),
    (try_begin),
      (prop_instance_is_valid, ":inst"),
      (scene_prop_get_slot, ":drv_anim", ":inst", slot_chariot_driver_anim),
      (scene_prop_get_slot, ":mnt_prof", ":inst", slot_chariot_seat_profile),
      (scene_prop_set_slot, ":inst", slot_chariot_init_state, 1),
    (try_end),
    (agent_set_animation, ":rider", ":drv_anim"),
    (try_begin),
      (neg|agent_is_non_player, ":rider"),
      (assign, "$g_player_chariot_horse", ":horse"),
      (try_begin),
        (ge, ":mnt_prof", 5),
        (display_message, "@Driving motor vehicle! [G] Full Throttle | [B] Board Ally | [N] Unload All | [V] Chase Cam", chr_color_info),
      (else_try),
        (display_message, "@Driving vehicle! [G] Whip Sprint | [B] Board Ally | [N] Unload All | [V] Chase Cam", chr_color_info),
      (try_end),
    (try_end),
  ]),
  (ti_on_agent_dismount, 0, 0, [], [
    (store_trigger_param_1, ":rider"),
    (store_trigger_param_2, ":horse"),
    (agent_is_active, ":horse"),
    (agent_get_item_id, ":item_id", ":horse"),
    (is_between, ":item_id", chariots_begin, chariots_end),
    (try_begin),
      (agent_is_active, ":rider"),
      (agent_is_alive, ":rider"),
      (agent_get_slot, ":d_inst", ":horse", slot_agent_chariot_prop_instance),
      (assign, ":d_prof", 0),
      (try_begin),
        (prop_instance_is_valid, ":d_inst"),
        (scene_prop_get_slot, ":d_prof", ":d_inst", slot_chariot_seat_profile),
      (try_end),
      (try_begin),
        (ge, ":d_prof", 6),
        (set_fixed_point_multiplier, 100),
        (agent_get_position, pos10, ":horse"),
        (copy_position, pos13, pos10),
        (position_move_z, pos13, 80),
        (init_position, pos12),
        (position_set_x, pos12, -140),
        (position_set_y, pos12, 0),
        (position_set_z, pos12, 80),
        (position_transform_position_to_parent, pos14, pos10, pos12),
        (try_begin),
          (position_has_line_of_sight_to_position, pos13, pos14),
          (copy_position, pos11, pos14),
        (else_try),
          (position_set_x, pos12, 140),
          (position_transform_position_to_parent, pos14, pos10, pos12),
          (copy_position, pos11, pos14),
        (try_end),
        (position_set_z_to_ground_level, pos11),
        (agent_set_position, ":rider", pos11),
      (try_end),
      (agent_set_animation, ":rider", "anim_dismount_chariot", 0),
      (neg|agent_is_non_player, ":rider"),
      (assign, "$g_player_chariot_horse", -1),
      (assign, "$g_chariot_cam_enabled", 0),
      (mission_cam_set_mode, 0, 0, 0),
    (try_end),
  ]),
  (ti_on_agent_killed_or_wounded, 0, 0, [], [
    (store_trigger_param_1, ":agent"),
    (try_begin),
      (agent_is_active, ":agent"),
      (agent_slot_ge, ":agent", slot_agent_chariot_passenger_of, 1),
      (call_script, "script_chariot_disembark_passenger", ":agent"),
    (try_end),
    (try_begin),
      (ge, "$g_player_chariot_horse", 0),
      (this_or_next|eq, ":agent", "$g_player_chariot_horse"),
      (neg|agent_is_non_player, ":agent"),
      (assign, "$g_player_chariot_horse", -1),
      (assign, "$g_chariot_cam_enabled", 0),
      (mission_cam_set_mode, 0, 0, 0),
    (try_end),
  ]),
  # Per-frame passenger sync + optional wide chase cam + Arrow Key helm control for 1860 platforms
  (0, 0, 0, [], [
    (call_script, "script_sync_chariot_passengers"),
    (try_begin),
      (eq, "$g_chariot_cam_enabled", 1),
      (ge, "$g_player_chariot_horse", 0),
      (agent_is_active, "$g_player_chariot_horse"),
      (agent_is_alive, "$g_player_chariot_horse"),
      (neg|is_camera_in_first_person),
      (set_fixed_point_multiplier, 100),
      (mission_cam_set_mode, 1),
      (agent_get_position, pos47, "$g_player_chariot_horse"),
      (position_move_z, pos47, 360),
      (position_move_y, pos47, -750),
      (mission_cam_set_position, pos47),
    (try_end),
    # PF_1.0 free-deck platform steering via Arrow Keys
    (get_player_agent_no, ":player"),
    (try_begin),
      (agent_is_active, ":player"),
      (agent_is_alive, ":player"),
      (try_for_range, ":fpk", ferry_props_begin, ferry_props_end),
        (scene_prop_get_num_instances, ":fcnt", ":fpk"),
        (gt, ":fcnt", 0),
        (try_for_range, ":fi", 0, ":fcnt"),
          (scene_prop_get_instance, ":finst", ":fpk", ":fi"),
          (prop_instance_is_valid, ":finst"),
          (this_or_next|scene_prop_slot_eq, ":finst", slot_ferry_helmsman, ":player"),
          (scene_prop_has_agent_on_it, ":finst", ":player"),
          (scene_prop_get_slot, ":spd", ":finst", slot_ferry_speed),
          (scene_prop_get_slot, ":trn", ":finst", slot_ferry_turn),
          (try_begin),
            (key_clicked, key_up),
            (val_add, ":spd", 1),
            (val_clamp, ":spd", -2, 5),
            (scene_prop_set_slot, ":finst", slot_ferry_speed, ":spd"),
            (assign, reg1, ":spd"),
            (display_message, "@Platform speed: {{reg1}}", chr_color_info),
          (else_try),
            (key_clicked, key_down),
            (val_sub, ":spd", 1),
            (val_clamp, ":spd", -2, 5),
            (scene_prop_set_slot, ":finst", slot_ferry_speed, ":spd"),
            (assign, reg1, ":spd"),
            (display_message, "@Platform speed: {{reg1}}", chr_color_info),
          (else_try),
            (key_clicked, key_left),
            (val_add, ":trn", 1),
            (val_clamp, ":trn", -3, 4),
            (scene_prop_set_slot, ":finst", slot_ferry_turn, ":trn"),
            (assign, reg1, ":trn"),
            (display_message, "@Platform rudder: {{reg1}}", chr_color_info),
          (else_try),
            (key_clicked, key_right),
            (val_sub, ":trn", 1),
            (val_clamp, ":trn", -3, 4),
            (scene_prop_set_slot, ":finst", slot_ferry_turn, ":trn"),
            (assign, reg1, ":trn"),
            (display_message, "@Platform rudder: {{reg1}}", chr_color_info),
          (try_end),
        (try_end),
      (try_end),
    (try_end),
  ]),
  # [G] Whip Sprint (+25% speed for 6s, small horse HP stamina cost)
  (0, 0, 0, [(key_clicked, key_g)], [
    (get_player_agent_no, ":player"),
    (agent_is_active, ":player"),
    (agent_is_alive, ":player"),
    (agent_get_horse, ":horse", ":player"),
    (agent_is_active, ":horse"),
    (agent_is_alive, ":horse"),
    (agent_get_item_id, ":item_id", ":horse"),
    (is_between, ":item_id", chariots_begin, chariots_end),
    (store_mission_timer_a, ":now_sec"),
    (store_add, ":whip_end", ":now_sec", 6),
    (agent_set_slot, ":horse", slot_agent_chariot_whip_until, ":whip_end"),
    (agent_set_horse_speed_factor, ":horse", 125),
    (agent_get_position, pos45, ":horse"),
    (agent_get_slot, ":b_inst", ":horse", slot_agent_chariot_prop_instance),
    (assign, ":b_prof", 0),
    (try_begin),
      (prop_instance_is_valid, ":b_inst"),
      (scene_prop_get_slot, ":b_prof", ":b_inst", slot_chariot_seat_profile),
    (try_end),
    (try_begin),
      (ge, ":b_prof", 5),
      (play_sound_at_position, "snd_veh_car_loop", pos45),
      (display_message, "@Full throttle boost! (+25% speed for 6s)", chr_color_gold),
    (else_try),
      (play_sound_at_position, "snd_chariot_whip", pos45),
      (store_agent_hit_points, ":hp", ":horse", 1),
      (try_begin),
        (gt, ":hp", 18),
        (val_sub, ":hp", 6),
        (agent_set_hit_points, ":horse", ":hp", 1),
      (try_end),
      (display_message, "@Whip sprint! (+25% speed for 6s)", chr_color_gold),
    (try_end),
  ]),
  # [B] Context-smart Multi-Passenger Boarding
  (0, 0, 0, [(key_clicked, key_b)], [
    (get_player_agent_no, ":player"),
    (agent_is_active, ":player"),
    (agent_is_alive, ":player"),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos40, ":player"),
    (agent_get_horse, ":p_horse", ":player"),
    (try_begin),
      # Case 1: Player is driving a chariot -> order nearest friendly foot soldier < 9m to board!
      (gt, ":p_horse", -1),
      (agent_is_active, ":p_horse"),
      (agent_get_item_id, ":p_item", ":p_horse"),
      (is_between, ":p_item", chariots_begin, chariots_end),
      (agent_get_slot, ":p_inst", ":p_horse", slot_agent_chariot_prop_instance),
      (prop_instance_is_valid, ":p_inst"),
      (agent_get_team, ":p_team", ":player"),
      (assign, ":best_ally", -1),
      (assign, ":best_d", 900),
      (try_for_agents, ":ally"),
        (agent_is_active, ":ally"),
        (agent_is_alive, ":ally"),
        (agent_is_human, ":ally"),
        (neq, ":ally", ":player"),
        (agent_get_team, ":at", ":ally"),
        (eq, ":at", ":p_team"),
        (agent_get_horse, ":ah", ":ally"),
        (lt, ":ah", 0),
        (neg|agent_slot_ge, ":ally", slot_agent_chariot_passenger_of, 1),
        (agent_get_position, pos41, ":ally"),
        (get_distance_between_positions, ":d", pos40, pos41),
        (lt, ":d", ":best_d"),
        (assign, ":best_d", ":d"),
        (assign, ":best_ally", ":ally"),
      (try_end),
      (try_begin),
        (gt, ":best_ally", -1),
        (call_script, "script_chariot_board_passenger", ":best_ally", ":p_inst"),
        (try_begin),
          (eq, reg0, 1),
          (display_message, "@Friendly soldier boarded your chariot! [N] to unload.", chr_color_good),
        (else_try),
          (display_message, "@Your chariot has no free passenger seats!", chr_color_warn),
        (try_end),
      (else_try),
        (display_message, "@No friendly foot soldier within 9m to board.", chr_color_warn),
      (try_end),
    (else_try),
      # Case 2: Player is on foot -> board nearest chariot within 4.5m as passenger!
      (assign, ":best_inst", -1),
      (assign, ":best_d", 450),
      (try_for_range, ":pk", chariot_props_begin, chariot_props_end),
        (scene_prop_get_num_instances, ":cnt", ":pk"),
        (gt, ":cnt", 0),
        (try_for_range, ":idx", 0, ":cnt"),
          (scene_prop_get_instance, ":inst", ":pk", ":idx"),
          (prop_instance_is_valid, ":inst"),
          (prop_instance_get_position, pos42, ":inst"),
          (get_distance_between_positions, ":d", pos40, pos42),
          (lt, ":d", ":best_d"),
          (assign, ":best_d", ":d"),
          (assign, ":best_inst", ":inst"),
        (try_end),
      (try_end),
      (try_begin),
        (gt, ":best_inst", -1),
        (call_script, "script_chariot_board_passenger", ":player", ":best_inst"),
      (else_try),
        (display_message, "@No chariot within 4.5m to board.", chr_color_warn),
      (try_end),
    (try_end),
  ]),
  # [N] Disembark passenger / unload all passengers from player's chariot
  (0, 0, 0, [(key_clicked, key_n)], [
    (get_player_agent_no, ":player"),
    (agent_is_active, ":player"),
    (try_begin),
      (agent_slot_ge, ":player", slot_agent_chariot_passenger_of, 1),
      (call_script, "script_chariot_disembark_passenger", ":player"),
    (else_try),
      (agent_get_horse, ":p_horse", ":player"),
      (gt, ":p_horse", -1),
      (agent_is_active, ":p_horse"),
      (agent_get_item_id, ":p_item", ":p_horse"),
      (is_between, ":p_item", chariots_begin, chariots_end),
      (agent_get_slot, ":p_inst", ":p_horse", slot_agent_chariot_prop_instance),
      (prop_instance_is_valid, ":p_inst"),
      (try_for_range, ":seat", 1, 4),
        (store_add, ":slot_id", slot_chariot_passenger_1, ":seat"),
        (val_sub, ":slot_id", 1),
        (scene_prop_get_slot, ":pax", ":p_inst", ":slot_id"),
        (gt, ":pax", -1),
        (call_script, "script_chariot_disembark_passenger", ":pax"),
      (try_end),
      (display_message, "@Unloaded all passengers.", chr_color_info),
    (try_end),
  ]),
  # [V] Toggle optional wide Hippodrome chase camera
  (0, 0, 0, [(key_clicked, key_v)], [
    (try_begin),
      (eq, "$g_chariot_cam_enabled", 0),
      (assign, "$g_chariot_cam_enabled", 1),
      (display_message, "@Wide chariot chase camera: ON", chr_color_info),
    (else_try),
      (assign, "$g_chariot_cam_enabled", 0),
      (mission_cam_set_mode, 0, 0, 0),
      (display_message, "@Wide chariot chase camera: OFF", chr_color_info),
    (try_end),
  ]),
  # Periodic physics, wheel animation, trample/scythe damage, free-deck platforms, AI breakthrough tactics
  (0.10, 0, 0, [], [
    (call_script, "script_chariot_trample_and_scythe_damage"),
    (call_script, "script_tick_free_deck_platforms"),
  ]),
  (0.20, 0, 0, [], [
    (call_script, "script_chariot_tick_physics_and_wheels"),
  ]),
  (1.50, 0, 0, [], [
    (call_script, "script_chariot_ai_tactics"),
  ]),
]
{END}_COMMON
"""

TEST_MISSIONS_BLOCK = f"""{BEGIN}_MISSIONS
  (
    "chariot_sandbox", mtf_battle_mode, -1,
    "Chariot Proving Grounds",
    [
      (0, mtef_visitor_source|mtef_team_0, 0, aif_start_alarmed, 1, []),
    ],
    [
      (ti_tab_pressed, 0, 0, [], [
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (jump_to_menu, "mnu_chariot_proving_grounds"),
        (finish_mission, 0),
      ]),
      # Initialize all 4 Proving Ground zones on start
      (0, 0, ti_once, [], [
        (team_set_relation, 0, 1, -1),
        (team_set_relation, 1, 0, -1),
        (set_fixed_point_multiplier, 100),
        # Zone A: 11 classical driveable chariots/wagons at EP 10..20
        (try_for_range, ":offset", 0, 11),
          (store_add, ":ep", 10, ":offset"),
          (store_add, ":itm", "itm_chariot_biga_red", ":offset"),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_horse, ":itm", 0),
          (assign, ":h", reg0),
          (call_script, "script_ensure_horse_chariot_prop", ":h"),
        (try_end),
        # Zone E: 11 Phase-2 cross-era vehicles (Chu + 1866/ACWR + DZB modern) at EP 50..60
        (try_for_range, ":offset", 0, 11),
          (store_add, ":ep", 50, ":offset"),
          (store_add, ":itm", "itm_chariot_zhanguo_chu", ":offset"),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_horse, ":itm", 0),
          (assign, ":h", reg0),
          (call_script, "script_ensure_horse_chariot_prop", ":h"),
        (try_end),
        # Zone A: 4 friendly archers/javelineers at EP 21..24 for boarding test
        (try_for_range, ":ep", 21, 23),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_chariot_archer"),
          (agent_set_team, reg0, 0),
        (try_end),
        (try_for_range, ":ep", 23, 25),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_chariot_javelineer"),
          (agent_set_team, reg0, 0),
        (try_end),
        # Zone A: 1 patrolling AI friendly Quadriga at EP 25 (test boarding a moving AI chariot!)
        (entry_point_get_position, pos5, 25),
        (set_spawn_position, pos5),
        (spawn_agent, "trp_hellenic_royal_charioteer"),
        (assign, "$g_sandbox_patrol_driver", reg0),
        (agent_set_team, "$g_sandbox_patrol_driver", 0),
        (assign, "$g_sandbox_patrol_wp", 26),
        # Zone B: 2 spare saddle horses at EP 29..30 for PF_1.0 cart hitching
        (try_for_range, ":ep", 29, 31),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_horse, "itm_saddle_horse", 0),
        (try_end),
        # Zone C: initial 20 enemy infantry target phalanx at EP 31..35
        (try_for_range, ":ep", 31, 36),
          (entry_point_get_position, pos5, ":ep"),
          (try_for_range, ":row", 0, 4),
            (copy_position, pos6, pos5),
            (store_mul, ":dx", ":row", 160),
            (val_sub, ":dx", 240),
            (position_move_x, pos6, ":dx"),
            (set_spawn_position, pos6),
            (spawn_agent, "trp_arena_training_fighter_1"),
            (agent_set_team, reg0, 1),
            (agent_set_stand_animation, reg0, "anim_stand"),
          (try_end),
        (try_end),
        (display_message, "@=== CHARIOT PROVING GROUNDS === [H] Show Controls | [R] Respawn Phalanx | [T] 4v4 AI Chariot Wave | [Tab] Menu", chr_color_gold),
      ]),
      # Keep friendly patrol Quadriga circling EP 25..28 smoothly
      (2.0, 0, 0, [], [
        (try_begin),
          (gt, "$g_sandbox_patrol_driver", -1),
          (agent_is_active, "$g_sandbox_patrol_driver"),
          (agent_is_alive, "$g_sandbox_patrol_driver"),
          (entry_point_get_position, pos5, "$g_sandbox_patrol_wp"),
          (agent_set_scripted_destination, "$g_sandbox_patrol_driver", pos5),
          (agent_get_position, pos6, "$g_sandbox_patrol_driver"),
          (get_distance_between_positions_in_meters, ":d", pos6, pos5),
          (lt, ":d", 8),
          (val_add, "$g_sandbox_patrol_wp", 1),
          (try_begin),
            (gt, "$g_sandbox_patrol_wp", 28),
            (assign, "$g_sandbox_patrol_wp", 25),
          (try_end),
        (try_end),
      ]),
      # [H] Help overlay
      (0, 0, 0, [(key_clicked, key_h)], [
        (display_message, "@Controls: Mount Horse=[F] | Board/Unload Passenger=[B]/[N] or [F] | Whip Sprint=[G] | Chase Cam=[V]", chr_color_gold),
        (display_message, "@PF Carts (Left Zone): [F] Hitch/Unhitch | Ferry/Raft: [F] Helm + Arrow Keys | [R] Targets | [T] 4v4 Wave | [Tab] Exit", chr_color_info),
      ]),
      # [R] Respawn enemy phalanx target lane
      (0, 0, 0, [(key_clicked, key_r)], [
        (set_fixed_point_multiplier, 100),
        (try_for_range, ":ep", 31, 36),
          (entry_point_get_position, pos5, ":ep"),
          (try_for_range, ":row", 0, 4),
            (copy_position, pos6, pos5),
            (store_mul, ":dx", ":row", 160),
            (val_sub, ":dx", 240),
            (position_move_x, pos6, ":dx"),
            (set_spawn_position, pos6),
            (spawn_agent, "trp_arena_training_fighter_1"),
            (agent_set_team, reg0, 1),
          (try_end),
        (try_end),
        (display_message, "@Respawned 20 target infantry in Trample Lane!", chr_color_good),
      ]),
      # [T] Spawn 4v4 AI Scythed Chariot skirmish wave
      (0, 0, 0, [(key_clicked, key_t)], [
        (set_fixed_point_multiplier, 100),
        (try_for_range, ":ep", 40, 44),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_royal_charioteer"),
          (agent_set_team, reg0, 0),
          (position_move_y, pos5, -450),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_chariot_javelineer"),
          (agent_set_team, reg0, 0),
        (try_end),
        (try_for_range, ":ep", 44, 48),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_scythed_charioteer"),
          (agent_set_team, reg0, 1),
          (position_move_y, pos5, 450),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_chariot_archer"),
          (agent_set_team, reg0, 1),
        (try_end),
        (display_message, "@Spawned 4v4 AI Chariot + Archer/Javelineer skirmish wave!", chr_color_alert),
      ]),
    ] + common_chariot_triggers,
  ),

  (
    "chariot_race", mtf_battle_mode, -1,
    "Olympia Hippodrome 7-Chariot Race",
    [
      (0, mtef_visitor_source|mtef_team_1, af_override_everything, 0, 1, [itm_red_tunic, itm_leather_boots, itm_chariot_biga_red]),
      (8, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_red_tunic, itm_leather_boots, itm_chariot_biga_red]),
      (9, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_blue_tunic, itm_leather_boots, itm_chariot_biga_blue]),
      (10, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_green_tunic, itm_leather_boots, itm_chariot_celtic]),
      (11, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_linen_tunic, itm_leather_boots, itm_chariot_wd_classic]),
      (12, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_tunic_with_green_cape, itm_leather_boots, itm_chariot_quadriga_gold]),
      (13, mtef_visitor_source|mtef_team_0, af_override_everything, 0, 1, [itm_sarranid_cloth_robe, itm_leather_boots, itm_chariot_persian_scythed]),
    ],
    [
      (ti_before_mission_start, 0, 0, [], [
        (team_set_relation, 0, 1, 1),
        (team_set_relation, 1, 0, 1),
        (assign, "$g_race_state", 0),   # 0=waiting K, 1=racing, 2=finished
        (assign, "$g_race_winner", -1),
      ]),
      (ti_tab_pressed, 0, 0, [], [
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (tutorial_message, -1),
        (jump_to_menu, "mnu_chariot_proving_grounds"),
        (finish_mission, 0),
      ]),
      (ti_on_agent_spawn, 0, 0, [], [
        (store_trigger_param_1, ":ag"),
        (agent_is_human, ":ag"),
        (agent_set_slot, ":ag", slot_agent_race_waypoint, 48),
        (agent_set_slot, ":ag", slot_agent_race_progress, 0),
        (agent_get_position, pos1, ":ag"),
        (try_for_range, ":ep", 8, 15),
          (entry_point_get_position, pos2, ":ep"),
          (get_distance_between_positions, ":d", pos1, pos2),
          (lt, ":d", 150),
          (store_sub, ":lane", ":ep", 8),
          (agent_set_slot, ":ag", slot_agent_race_lane_offset, ":lane"),
        (try_end),
        (try_begin),
          (neg|agent_is_non_player, ":ag"),
          (agent_get_position, pos40, ":ag"),
        (try_end),
      ]),
      # Pre-start lock & live HUD
      (0.30, 0, 0, [], [
        (try_begin),
          (eq, "$g_race_state", 0),
          (tutorial_message_set_size, 18, 18),
          (tutorial_message_set_position, 500, 620),
          (tutorial_message_set_center_justify, 1),
          (tutorial_message_set_background, 0),
          (tutorial_message, "@OLYMPIA HIPPODROME - 3 LAPS^^Press [K] to blow the starting horn!^([G] Whip Sprint, [V] Chase Cam, [Tab] Exit)", 0xFFFFDD44),
          (get_player_agent_no, ":pl"),
          (try_begin),
            (agent_is_active, ":pl"),
            (agent_get_horse, ":ph", ":pl"),
            (gt, ":ph", -1),
            (agent_set_position, ":ph", pos40),
          (try_end),
        (else_try),
          (eq, "$g_race_state", 1),
          (get_player_agent_no, ":pl"),
          (agent_get_slot, ":prog", ":pl", slot_agent_race_progress),
          (store_div, ":lap", ":prog", 10),
          (val_add, ":lap", 1),
          (val_min, ":lap", 3),
          (assign, reg1, ":lap"),
          (assign, reg2, ":prog"),
          (tutorial_message_set_size, 18, 18),
          (tutorial_message_set_position, 500, 660),
          (tutorial_message_set_center_justify, 1),
          (tutorial_message_set_background, 0),
          (tutorial_message, "@Lap {{reg1}} / 3  |  Checkpoints: {{reg2}} / 30", 0xFFFFFFCC),
        (try_end),
      ]),
      # Spawn cheering grandstand spectators on EPs 29..44 (mix seated Bones of Ragnvald + standing ACAN)
      (0, 0, ti_once, [], [
        (try_for_range, ":ep", 29, 45),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_town_walker_1"),
          (agent_set_team, reg0, 0),
          (store_mod, ":is_odd", ":ep", 2),
          (try_begin),
            (eq, ":is_odd", 0),
            (agent_set_stand_animation, reg0, "anim_arena_sit_cheer"),
            (agent_set_animation, reg0, "anim_arena_sit_cheer"),
          (else_try),
            (agent_set_stand_animation, reg0, "anim_circus_cheer"),
            (agent_set_animation, reg0, "anim_circus_cheer"),
          (try_end),
        (try_end),
      ]),
      # [K] Start race!
      (0, 0, ti_once, [(eq, "$g_race_state", 0), (key_clicked, key_k)], [
        (assign, "$g_race_state", 1),
        (tutorial_message, -1),
        (play_sound, "snd_chariot_race_horn"),
        (display_message, "@The trumpets roar! GO! GO! GO!", chr_color_gold),
        (set_fixed_point_multiplier, 100),
        (try_for_agents, ":ag"),
          (agent_is_human, ":ag"),
          (agent_is_alive, ":ag"),
          (agent_is_non_player, ":ag"),
          (agent_get_slot, ":lane", ":ag", slot_agent_race_lane_offset),
          (store_mod, ":is_outer", ":lane", 2),
          (try_begin),
            (eq, ":is_outer", 1),
            (assign, ":target_ep", 18),
          (else_try),
            (assign, ":target_ep", 48),
          (try_end),
          (entry_point_get_position, pos4, ":target_ep"),
          (store_div, ":sub_lane", ":lane", 2),
          (val_sub, ":sub_lane", 1),
          (store_mul, ":lx", ":sub_lane", 90),
          (position_move_x, pos4, ":lx"),
          (agent_set_scripted_destination, ":ag", pos4),
        (try_end),
      ]),
      # Dual-gate oval checkpoint & AI race loop
      (0.25, 0, 0, [(eq, "$g_race_state", 1)], [
        (set_fixed_point_multiplier, 100),
        (try_for_agents, ":ag"),
          (agent_is_human, ":ag"),
          (agent_is_alive, ":ag"),
          (agent_get_slot, ":wp", ":ag", slot_agent_race_waypoint),
          (agent_get_slot, ":prog", ":ag", slot_agent_race_progress),
          (store_sub, ":wp_inner", ":wp", 30),
          (agent_get_position, pos1, ":ag"),
          (entry_point_get_position, pos2, ":wp"),
          (entry_point_get_position, pos3, ":wp_inner"),
          (get_distance_between_positions_in_meters, ":d1", pos1, pos2),
          (get_distance_between_positions_in_meters, ":d2", pos1, pos3),
          # AI random whip sprint bursts
          (try_begin),
            (agent_is_non_player, ":ag"),
            (store_random_in_range, ":roll", 0, 40),
            (eq, ":roll", 0),
            (agent_get_horse, ":ah", ":ag"),
            (gt, ":ah", -1),
            (store_mission_timer_a, ":now_sec"),
            (store_add, ":wend", ":now_sec", 4),
            (agent_set_slot, ":ah", slot_agent_chariot_whip_until, ":wend"),
            (agent_set_horse_speed_factor, ":ah", 118),
          (try_end),
          (this_or_next|lt, ":d1", 28),
          (lt, ":d2", 28),
          (val_add, ":prog", 1),
          (agent_set_slot, ":ag", slot_agent_race_progress, ":prog"),
          (val_add, ":wp", 1),
          (try_begin),
            (gt, ":wp", 57),
            (assign, ":wp", 48),
          (try_end),
          (agent_set_slot, ":ag", slot_agent_race_waypoint, ":wp"),
          (try_begin),
            (agent_is_non_player, ":ag"),
            (agent_get_slot, ":lane", ":ag", slot_agent_race_lane_offset),
            (store_mod, ":is_outer", ":lane", 2),
            (try_begin),
              (eq, ":is_outer", 1),
              (store_sub, ":target_ep", ":wp", 30),
            (else_try),
              (assign, ":target_ep", ":wp"),
            (try_end),
            (entry_point_get_position, pos4, ":target_ep"),
            (store_div, ":sub_lane", ":lane", 2),
            (val_sub, ":sub_lane", 1),
            (store_mul, ":lx", ":sub_lane", 90),
            (position_move_x, pos4, ":lx"),
            (agent_set_scripted_destination, ":ag", pos4),
          (try_end),
          (try_begin),
            (ge, ":prog", 30),
            (eq, "$g_race_winner", -1),
            (assign, "$g_race_winner", ":ag"),
            (assign, "$g_race_state", 2),
            (play_sound, "snd_chariot_race_horn"),
            (try_begin),
              (neg|agent_is_non_player, ":ag"),
              (troop_add_gold, "trp_player", 1000),
              (display_message, "@VICTORY! You won the Olympia Hippodrome Chariot Race! (+1000 denars) Press [Tab] to return.", chr_color_gold),
            (else_try),
              (agent_get_troop_id, ":wt", ":ag"),
              (str_store_troop_name, s1, ":wt"),
              (display_message, "@{{s1}} wins the chariot race! Press [Tab] to return.", chr_color_warn),
            (try_end),
          (try_end),
        (try_end),
      ]),
    ] + common_chariot_triggers,
  ),

  (
    "chariot_battle", mtf_battle_mode, -1,
    "Gaugamela Chariot Skirmish",
    [
      (0, mtef_visitor_source|mtef_team_0, 0, aif_start_alarmed, 1, []),
    ],
    [
      (ti_tab_pressed, 0, 0, [], [
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (jump_to_menu, "mnu_chariot_proving_grounds"),
        (finish_mission, 0),
      ]),
      (0, 0, ti_once, [], [
        (team_set_relation, 0, 1, -1),
        (team_set_relation, 1, 0, -1),
        (set_fixed_point_multiplier, 100),
        # Friendly Hellenic chariot wing + archers/javelineers
        (try_for_range, ":ep", 40, 44),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_royal_charioteer"),
          (agent_set_team, reg0, 0),
          (position_move_y, pos5, -450),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_chariot_javelineer"),
          (agent_set_team, reg0, 0),
        (try_end),
        (entry_point_get_position, pos5, 10),
        (set_spawn_position, pos5),
        (spawn_horse, "itm_chariot_quadriga_gold", 0),
        (call_script, "script_ensure_horse_chariot_prop", reg0),
        # Persian Scythed Quadrigas + Immortal archers + infantry line
        (try_for_range, ":ep", 44, 48),
          (entry_point_get_position, pos5, ":ep"),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_scythed_charioteer"),
          (agent_set_team, reg0, 1),
          (position_move_y, pos5, 450),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_chariot_archer"),
          (agent_set_team, reg0, 1),
        (try_end),
        (try_for_range, ":ep", 31, 36),
          (entry_point_get_position, pos5, ":ep"),
          (try_for_range, ":r", 0, 4),
            (copy_position, pos6, pos5),
            (store_mul, ":dx", ":r", 170),
            (val_sub, ":dx", 250),
            (position_move_x, pos6, ":dx"),
            (set_spawn_position, pos6),
            (spawn_agent, "trp_arena_training_fighter_1"),
            (agent_set_team, reg0, 1),
          (try_end),
        (try_end),
        (display_message, "@GAUGAMELA SKIRMISH! Mount the golden Quadriga ahead or lead the charge! [B] Board Ally | [G] Whip Sprint | [Tab] Menu", chr_color_gold),
      ]),
    ] + common_chariot_triggers,
  ),

  (
    "chariot_mountain_sandbox", mtf_battle_mode, -1,
    "Rolling Mountain Terrain Vehicle Trial",
    [
      (0, mtef_visitor_source|mtef_team_0, 0, aif_start_alarmed, 1, []),
    ],
    [
      (ti_tab_pressed, 0, 0, [], [
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (jump_to_menu, "mnu_chariot_proving_grounds"),
        (finish_mission, 0),
      ]),
      # Snap player cleanly onto procedural hillside ground height at EP 0
      (ti_on_agent_spawn, 0, 0, [], [
        (store_trigger_param_1, ":ag"),
        (agent_is_active, ":ag"),
        (neg|agent_is_non_player, ":ag"),
        (set_fixed_point_multiplier, 100),
        (entry_point_get_position, pos5, 0),
        (position_set_z_to_ground_level, pos5),
        (agent_set_position, ":ag", pos5),
      ]),
      # Initialize all Mountain Trial zones snapped to 3D hillside ground height
      (0, 0, ti_once, [], [
        (team_set_relation, 0, 1, -1),
        (team_set_relation, 1, 0, -1),
        (set_fixed_point_multiplier, 100),
        # Zone A: 11 classical vehicles at EP 10..20
        (try_for_range, ":offset", 0, 11),
          (store_add, ":ep", 10, ":offset"),
          (store_add, ":itm", "itm_chariot_biga_red", ":offset"),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_horse, ":itm", 0),
          (assign, ":h", reg0),
          (call_script, "script_ensure_horse_chariot_prop", ":h"),
        (try_end),
        # Zone E: 11 cross-era vehicles at EP 50..60
        (try_for_range, ":offset", 0, 11),
          (store_add, ":ep", 50, ":offset"),
          (store_add, ":itm", "itm_chariot_zhanguo_chu", ":offset"),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_horse, ":itm", 0),
          (assign, ":h", reg0),
          (call_script, "script_ensure_horse_chariot_prop", ":h"),
        (try_end),
        # 4 friendly archers/javelineers at EP 21..24
        (try_for_range, ":ep", 21, 23),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_chariot_archer"),
          (agent_set_team, reg0, 0),
        (try_end),
        (try_for_range, ":ep", 23, 25),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_chariot_javelineer"),
          (agent_set_team, reg0, 0),
        (try_end),
        # Hillside patrol Quadriga climbing the western ridge & valley loop (EP 25..28)
        (entry_point_get_position, pos5, 25),
        (position_set_z_to_ground_level, pos5),
        (set_spawn_position, pos5),
        (spawn_agent, "trp_hellenic_royal_charioteer"),
        (assign, "$g_sandbox_patrol_driver", reg0),
        (agent_set_team, "$g_sandbox_patrol_driver", 0),
        (assign, "$g_sandbox_patrol_wp", 26),
        # 2 spare saddle horses at EP 29..30
        (try_for_range, ":ep", 29, 31),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_horse, "itm_saddle_horse", 0),
        (try_end),
        # Hillside target infantry ascending the slope (EP 31..35)
        (try_for_range, ":ep", 31, 36),
          (entry_point_get_position, pos5, ":ep"),
          (try_for_range, ":row", 0, 4),
            (copy_position, pos6, pos5),
            (store_mul, ":dx", ":row", 160),
            (val_sub, ":dx", 240),
            (position_move_x, pos6, ":dx"),
            (position_set_z_to_ground_level, pos6),
            (set_spawn_position, pos6),
            (spawn_agent, "trp_arena_training_fighter_1"),
            (agent_set_team, reg0, 1),
            (agent_set_stand_animation, reg0, "anim_stand"),
          (try_end),
        (try_end),
        (display_message, "@=== MOUNTAIN TERRAIN VEHICLE TRIAL === [H] Help | [R] Respawn Targets | [T] 4v4 Ridge Skirmish | [Tab] Menu", chr_color_gold),
      ]),
      # Hillside patrol Quadriga loop
      (2.0, 0, 0, [], [
        (try_begin),
          (gt, "$g_sandbox_patrol_driver", -1),
          (agent_is_active, "$g_sandbox_patrol_driver"),
          (agent_is_alive, "$g_sandbox_patrol_driver"),
          (entry_point_get_position, pos5, "$g_sandbox_patrol_wp"),
          (position_set_z_to_ground_level, pos5),
          (agent_set_scripted_destination, "$g_sandbox_patrol_driver", pos5),
          (agent_get_position, pos6, "$g_sandbox_patrol_driver"),
          (get_distance_between_positions_in_meters, ":d", pos6, pos5),
          (lt, ":d", 10),
          (val_add, "$g_sandbox_patrol_wp", 1),
          (try_begin),
            (gt, "$g_sandbox_patrol_wp", 28),
            (assign, "$g_sandbox_patrol_wp", 25),
          (try_end),
        (try_end),
      ]),
      (0, 0, 0, [(key_clicked, key_h)], [
        (display_message, "@Mountain Trial: Test slopes/ridges across all 22 vehicles! Mount=[F] | Pax=[B]/[N] | Boost=[G] | Cam=[V] | [Tab] Exit", chr_color_gold),
      ]),
      # [R] Respawn hillside targets
      (0, 0, 0, [(key_clicked, key_r)], [
        (set_fixed_point_multiplier, 100),
        (try_for_range, ":ep", 31, 36),
          (entry_point_get_position, pos5, ":ep"),
          (try_for_range, ":row", 0, 4),
            (copy_position, pos6, pos5),
            (store_mul, ":dx", ":row", 160),
            (val_sub, ":dx", 240),
            (position_move_x, pos6, ":dx"),
            (position_set_z_to_ground_level, pos6),
            (set_spawn_position, pos6),
            (spawn_agent, "trp_arena_training_fighter_1"),
            (agent_set_team, reg0, 1),
          (try_end),
        (try_end),
        (display_message, "@Respawned 20 hillside target infantry!", chr_color_good),
      ]),
      # [T] Spawn 4v4 ridge skirmish wave snapped to ground
      (0, 0, 0, [(key_clicked, key_t)], [
        (set_fixed_point_multiplier, 100),
        (try_for_range, ":ep", 40, 44),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_royal_charioteer"),
          (agent_set_team, reg0, 0),
          (position_move_y, pos5, -450),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_hellenic_chariot_javelineer"),
          (agent_set_team, reg0, 0),
        (try_end),
        (try_for_range, ":ep", 44, 48),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_scythed_charioteer"),
          (agent_set_team, reg0, 1),
          (position_move_y, pos5, 450),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (spawn_agent, "trp_persian_chariot_archer"),
          (agent_set_team, reg0, 1),
        (try_end),
        (display_message, "@Spawned 4v4 AI ridge skirmish wave!", chr_color_alert),
      ]),
    ] + common_chariot_triggers,
  ),
{END}_MISSIONS"""


def _hook_mt_by_name(txt: str, mt_name: str) -> str:
    """Append ' + common_chariot_triggers' to the closing trigger list of an active mission template."""
    starts = [(m.start(), m.group(1)) for m in re.finditer(r'^\s*\(\s*"([a-z0-9_]+)",', txt, flags=re.M)]
    for idx, (pos, name) in enumerate(starts):
        if name != mt_name:
            continue
        end_pos = starts[idx + 1][0] if idx + 1 < len(starts) else txt.rfind("]")
        chunk = txt[pos:end_pos]
        if mt_name == "arena_melee_fight":
            new_chunk, n = re.subn(r'(\btournament_triggers)(\s*\r?\n\s*\),)', r'\1 + common_chariot_triggers\2', chunk, count=1)
        elif mt_name == "bandit_lair":
            new_chunk, n = re.subn(r'(\])(\),)(\s*)$', r'\1 + common_chariot_triggers\2\3', chunk.rstrip(), count=1)
            if n == 1:
                new_chunk += chunk[len(chunk.rstrip()):]
        else:
            matches = list(re.finditer(r'(^\s*\])(,\s*\r?\n\s*\),)', chunk, flags=re.M))
            n = 0
            if matches:
                last = matches[-1]
                new_chunk = chunk[:last.start(1)] + last.group(1) + " + common_chariot_triggers" + chunk[last.end(1):]
                n = 1
        assert n == 1, f"Failed to hook common_chariot_triggers into mission template {mt_name!r} (matches={n})"
        return txt[:pos] + new_chunk + txt[end_pos:]
    raise AssertionError(f"Mission template {mt_name!r} not found")


def patch_mission_templates():
    txt = strip_block(read_ms("module_mission_templates.py"), "_COMMON")
    txt = strip_block(txt, "_MISSIONS")
    # Undo any previous '+ common_chariot_triggers' hooks cleanly
    txt = txt.replace(" + common_chariot_triggers", "")

    # 1. Insert common_chariot_triggers right before mission_templates = [
    anchor_mt = "mission_templates = ["
    assert anchor_mt in txt, "mission_templates = [ not found"
    txt = txt.replace(anchor_mt, COMMON_TRIGGERS_BLOCK + "\n" + anchor_mt, 1)

    # 2. Hook all active singleplayer combat/field/siege/arena mission templates
    hooked_mts = [
        "lead_charge",
        "village_attack_bandits",
        "bandits_at_night",
        "bandit_lair",
        "besiege_inner_battle_castle",
        "besiege_inner_battle_town_center",
        "castle_attack_walls_defenders_sally",
        "castle_attack_walls_belfry",
        "castle_attack_walls_ladder",
        "arena_melee_fight",
        "quick_battle_battle",
    ]
    for mt_name in hooked_mts:
        txt = _hook_mt_by_name(txt, mt_name)

    # 3. Append the 4 dedicated test mission templates
    txt = insert_before_last_bracket(txt, TEST_MISSIONS_BLOCK)
    write_ms("module_mission_templates.py", txt)
    print(f"[OK] module_mission_templates.py (common_chariot_triggers + {len(hooked_mts)} combat templates + 4 test templates)")


# ---------------------------------------------------------------------------
# 10. module_game_menus.py
# ---------------------------------------------------------------------------
START_BTN = f"""{BEGIN}_START
      ("enter_chariot_test",[],"[Test] Chariot Proving Grounds & Hippodrome Race",
       [(jump_to_menu, "mnu_chariot_proving_grounds")]),
{END}_START
"""

CAMP_BTN = f"""{BEGIN}_CAMP
      ("camp_chariot_test",[],"[Test] Chariot Proving Grounds & Hippodrome Race",
       [(jump_to_menu, "mnu_chariot_proving_grounds")]),
{END}_CAMP
"""

MENUS_BLOCK = f"""{BEGIN}_MENUS
  ("chariot_proving_grounds", mnf_scale_picture,
   "Chariot & Cross-Era Vehicle Proving Grounds^^Try 22 driveable vehicles (classical chariots, Chu 3-horse chariot, 1866/ACWR wagons, modern bikes/cars/APC), PF carts, multi-passenger boarding, and the Olympia race.",
   "none",
   [],
   [
     ("pg_sandbox", [], "Enter Proving Grounds Sandbox (22 Vehicles + Carts + Targets)", [
       (set_jump_mission, "mt_chariot_sandbox"),
       (modify_visitors_at_site, "scn_chariot_proving_ground"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_chariot_proving_ground"),
       (change_screen_mission),
     ]),
     ("pg_mountain", [], "Enter Rolling Mountain Terrain Physics Trial (22 Vehicles + Slopes)", [
       (set_jump_mission, "mt_chariot_mountain_sandbox"),
       (modify_visitors_at_site, "scn_chariot_mountain_trial"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_chariot_mountain_trial"),
       (change_screen_mission),
     ]),
     ("pg_race", [], "Olympia Hippodrome 7-Chariot Race (Choose Chariot)", [
       (jump_to_menu, "mnu_chariot_race_pick"),
     ]),
     ("pg_battle", [], "Gaugamela Chariot Skirmish (4v4 Scythed Chariots vs Phalanx)", [
       (set_jump_mission, "mt_chariot_battle"),
       (modify_visitors_at_site, "scn_chariot_proving_ground"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_chariot_proving_ground"),
       (change_screen_mission),
     ]),
     ("pg_equip", [], "Grant All 22 Vehicle Items & Ranged Weapons to Player Inventory", [
       (try_for_range, ":itm", chariots_begin, chariots_end),
         (troop_add_item, "trp_player", ":itm"),
       (try_end),
       (troop_add_item, "trp_player", "itm_khergit_bow"),
       (troop_add_item, "trp_player", "itm_khergit_arrows"),
       (troop_add_item, "trp_player", "itm_light_crossbow"),
       (troop_add_item, "trp_player", "itm_bolts"),
       (troop_add_item, "trp_player", "itm_javelin"),
       (troop_add_item, "trp_player", "itm_sword_medieval_a"),
       (display_message, "@All 22 cross-era vehicle items + weapons added to your inventory!", chr_color_good),
     ]),
     ("pg_back_start", [], "Back to New Game Intro", [
       (jump_to_menu, "mnu_start_game_0"),
     ]),
     ("pg_back_map", [], "Return to World Map", [
       (change_screen_return),
     ]),
   ]),

  ("chariot_race_pick", mnf_scale_picture,
   "Choose your chariot for the 3-lap Olympia Hippodrome Race (6 AI rivals):",
   "none",
   [],
   [
     ("rp_red", [], "Biga Russata (Red Two-Horse Chariot)", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_biga_red"),
     ]),
     ("rp_gold", [], "Currus Triumphalis (Gold Four-Horse Quadriga)", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_quadriga_gold"),
     ]),
     ("rp_persia", [], "Persian Scythed Biga", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_persian_scythed"),
     ]),
     ("rp_heavy", [], "Gaugamela Heavy Scythed Quadriga", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_heavy_scythed_quadriga"),
     ]),
     ("rp_spiked", [], "Spiked-Wheel Riveted Chariot (WD9)", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_wd_spiked"),
     ]),
     ("rp_celtic", [], "Celtic War Chariot (Imperia)", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_celtic"),
     ]),
     ("rp_chu", [], "Chu 3-Horse War Chariot (Warring States)", [
       (call_script, "script_start_chariot_race_with", "itm_chariot_zhanguo_chu"),
     ]),
     ("rp_stagecoach", [], "1866 Four-Horse Stagecoach", [
       (call_script, "script_start_chariot_race_with", "itm_coach_1866_stagecoach"),
     ]),
     ("rp_harley", [], "Harley Flames Heavy Motorcycle (DZB)", [
       (call_script, "script_start_chariot_race_with", "itm_moto_harley_flames"),
     ]),
     ("rp_gto", [], "1970 Pontiac GTO Muscle Car (DZB)", [
       (call_script, "script_start_chariot_race_with", "itm_car_pontiac_gto"),
     ]),
     ("rp_back", [], "Back", [
       (jump_to_menu, "mnu_chariot_proving_grounds"),
     ]),
   ]),
{END}_MENUS"""

RACE_HELPER_SCRIPT = f"""{BEGIN}_RACE_HELPER
("start_chariot_race_with", [
  (store_script_param, ":player_chariot_item", 1),
  (set_jump_mission, "mt_chariot_race"),
  (modify_visitors_at_site, "scn_chariot_hippodrome_olympia"),
  (reset_visitors),
  (mission_tpl_entry_set_override_flags, "mt_chariot_race", 0, af_override_everything),
  (mission_tpl_entry_clear_override_items, "mt_chariot_race", 0),
  (mission_tpl_entry_add_override_item, "mt_chariot_race", 0, "itm_red_tunic"),
  (mission_tpl_entry_add_override_item, "mt_chariot_race", 0, "itm_leather_boots"),
  (mission_tpl_entry_add_override_item, "mt_chariot_race", 0, ":player_chariot_item"),
  (set_visitor, 0, "trp_player"),
  (set_visitor, 8, "trp_hippodrome_auriga_1"),
  (set_visitor, 9, "trp_hippodrome_auriga_2"),
  (set_visitor, 10, "trp_hippodrome_auriga_3"),
  (set_visitor, 11, "trp_hippodrome_auriga_4"),
  (set_visitor, 12, "trp_hippodrome_auriga_5"),
  (set_visitor, 13, "trp_hippodrome_auriga_6"),
  (jump_to_scene, "scn_chariot_hippodrome_olympia"),
  (change_screen_mission),
]),
{END}_RACE_HELPER"""


def patch_game_menus():
    # Also ensure helper script exists in module_scripts.py
    stxt = strip_block(read_ms("module_scripts.py"), "_RACE_HELPER")
    stxt = insert_before_last_bracket(stxt, RACE_HELPER_SCRIPT)
    write_ms("module_scripts.py", stxt)

    txt = strip_block(read_ms("module_game_menus.py"), "_START")
    txt = strip_block(txt, "_CAMP")
    txt = strip_block(txt, "_MENUS")

    # Insert button in mnu_start_game_0 right after "continue" option
    a1 = '("go_back",[],"Go back",'
    assert a1 in txt, "go_back anchor not found in start_game_0"
    txt = txt.replace(a1, START_BTN + "      " + a1, 1)

    # Insert button in mnu_camp right before "camp_action"
    a2 = '("camp_action",[],"Take an action.",'
    assert a2 in txt, "camp_action anchor not found in camp"
    txt = txt.replace(a2, CAMP_BTN + "      " + a2, 1)

    txt = insert_before_last_bracket(txt, MENUS_BLOCK)
    write_ms("module_game_menus.py", txt)
    print("[OK] module_game_menus.py (+ script_start_chariot_race_with)")


def main():
    patch_constants()
    patch_animations()
    patch_sounds()
    patch_scene_props()
    patch_items()
    patch_troops()
    patch_scripts()
    patch_scenes()
    patch_mission_templates()
    patch_game_menus()
    print("ALL module_system patches applied cleanly!")


if __name__ == "__main__":
    main()
