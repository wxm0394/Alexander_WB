#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Idempotent module_system & Simplified Chinese localization installer for the
0 A.D. (CC BY-SA 3.0) Four-Zone Open-Air Architecture, Foliage & Naval Museum
(`scn_0ad_open_air_museum` / `mt_0ad_open_air_museum` / `mnu_0ad_open_air_museum`).

Features:
  - One-click entry from New Game Intro (`mnu_start_game_0`), Camp Menu (`mnu_camp`),
    and Chariot Proving Grounds (`mnu_chariot_proving_grounds`).
  - Direct spawn choice into Central Hub or any of the 4 exhibition zones.
  - In-mission instant teleport hotkeys [5]..[9] & [0] (teleports player + horse/chariot together),
    plus mounted golden Quadriga, Persian Scythed Biga, spare Arabian horses, and 12 strolling walkers.
"""

from pathlib import Path
import re

TOOLS_DIR = Path(__file__).resolve().parent
MOD_DIR = TOOLS_DIR.parent
MS_DIR = MOD_DIR / "module_system"
CNS_DIR = MOD_DIR / "languages" / "cns"

BEGIN = "# === 0AD MUSEUM BEGIN ==="
END = "# === 0AD MUSEUM END ==="


def strip_block(text: str, suffix: str = "") -> str:
    b = f"{BEGIN}{suffix}"
    e = f"{END}{suffix}"
    pat = re.escape(b) + r"(?=\r?\n).*?" + re.escape(e) + r"(?=\r?\n|$)\r?\n?"
    return re.sub(pat, "", text, flags=re.S)


def read_ms(fn: str) -> str:
    return (MS_DIR / fn).read_text(encoding="latin1")


def write_ms(fn: str, text: str) -> None:
    (MS_DIR / fn).write_bytes(text.encode("latin1"))


def insert_before_last_bracket(text: str, block: str) -> str:
    idx = text.rfind("]")
    assert idx >= 0, "Closing ']' not found"
    return text[:idx] + block + "\n" + text[idx:]


def upsert_cns_csv(filename: str, rows: dict[str, str]) -> None:
    path = CNS_DIR / filename
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    out = []
    seen = set()
    for line in lines:
        if "|" in line:
            key = line.split("|", 1)[0].strip()
            if key in rows:
                out.append(f"{key}|{rows[key]}")
                seen.add(key)
                continue
        out.append(line)
    for k, v in rows.items():
        if k not in seen:
            out.append(f"{k}|{v}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8-sig")


STRINGS_BLOCK = f"""{BEGIN}
  ("0ad_museum_welcome", "[0 A.D. Museum] All 175 props loaded! Teleport: [5] Macedon | [6] Persia & Hanging Gardens | [7] Ptolemaic Egypt | [8] Athens & Sparta | [9] Warships & Siege | [0] Central Hub | [H] Help | [Tab] Exit"),
  ("0ad_museum_help", "[Controls] [5] Zone 1 Macedon (10) | [6] Zone 2 Persia & Gardens Foliage/Waterfall (36) | [7] Zone 3A Ptolemaic Egypt & Murals (28) | [8] Zone 3B Athens/Sparta/Greece (83) | [9] Zone 4 Naval Drydock & Siege (18) | [0] Central Chariots"),
  ("0ad_museum_tp_0", "Teleported to Central Triumphal Hub (Golden Quadriga & Scythed Chariot ready)."),
  ("0ad_museum_tp_1", "Teleported to [Zone 1: Macedon] - Inspect Wonder cypress cutouts, Civic Centre ivy normal-maps, Theater & Temple."),
  ("0ad_museum_tp_2", "Teleported to [Zone 2: Persia & Hanging Gardens] - Inspect 15 double-sided DXT5 trees/bushes, translucent waterfall, Apadana & Lamassu avenue."),
  ("0ad_museum_tp_3", "Teleported to [Zone 3A: Ptolemaic Egypt] - Inspect Temple giant-cane foliage, Barracks/Fortress cutout murals & Lighthouse."),
  ("0ad_museum_tp_6", "Teleported to [Zone 3B: Athens, Sparta & Hellenic States] - Inspect Propylaea, Gymnasium, Spartan Temple & broken roof-tile cutouts."),
  ("0ad_museum_tp_4", "Teleported to [Zone 4: Naval Drydock & Siege Arsenal] - Inspect Quinquereme, Trireme double-sided rigging shrouds, bronze rams, Oxybeles & Lithobolos."),
{END}"""

SCENES_BLOCK = f"""{BEGIN}
  ("0ad_open_air_museum", sf_generate, "none", "none", (-20,-20), (1000,1000), -100,
   "0x0000000730000000000fffff000000008000000000000000", [], [], "outer_terrain_plain"),
{END}"""

MISSION_BLOCK = f"""{BEGIN}
  (
    "0ad_open_air_museum", mtf_battle_mode, -1,
    "0 A.D. Four-Zone Open-Air Architecture & Naval Museum",
    [
      (0, mtef_visitor_source|mtef_team_0, af_override_horse, 0, 1, []),
    ],
    [
      (ti_tab_pressed, 0, 0, [], [
        (assign, "$g_chariot_cam_enabled", 0),
        (mission_cam_set_mode, 0, 0, 0),
        (jump_to_menu, "mnu_0ad_open_air_museum"),
        (finish_mission, 0),
      ]),
      # Place player at chosen starting zone EP ($g_0ad_museum_start_ep) and spawn tour vehicles + walkers
      (0, 0, ti_once, [], [
        (set_fixed_point_multiplier, 100),
        # Spawn Golden Quadriga (EP 10), Persian Scythed Biga (EP 11), and 2 fast Courser mounts (EP 12..13) at Central Hub
        (entry_point_get_position, pos5, 10),
        (position_set_z_to_ground_level, pos5),
        (set_spawn_position, pos5),
        (spawn_horse, "itm_chariot_quadriga_gold", 0),
        (call_script, "script_ensure_horse_chariot_prop", reg0),

        (entry_point_get_position, pos5, 11),
        (position_set_z_to_ground_level, pos5),
        (set_spawn_position, pos5),
        (spawn_horse, "itm_chariot_persian_scythed", 0),
        (call_script, "script_ensure_horse_chariot_prop", reg0),

        (entry_point_get_position, pos5, 12),
        (position_set_z_to_ground_level, pos5),
        (set_spawn_position, pos5),
        (spawn_horse, "itm_courser", 0),

        (entry_point_get_position, pos5, 13),
        (position_set_z_to_ground_level, pos5),
        (set_spawn_position, pos5),
        (spawn_horse, "itm_arabian_horse_b", 0),

        # Spawn 12 strolling museum visitors along the avenues (EP 32..43) to verify AIMesh & scale reference
        (try_for_range, ":ep", 32, 44),
          (entry_point_get_position, pos5, ":ep"),
          (position_set_z_to_ground_level, pos5),
          (set_spawn_position, pos5),
          (store_mod, ":odd", ":ep", 2),
          (try_begin),
            (eq, ":odd", 0),
            (spawn_agent, "trp_town_walker_1"),
          (else_try),
            (spawn_agent, "trp_town_walker_2"),
          (try_end),
          (agent_set_team, reg0, 0),
        (try_end),

        # Give player a fast horse right at their chosen entry point & snap there
        (get_player_agent_no, ":pl"),
        (try_begin),
          (ge, ":pl", 0),
          (agent_is_active, ":pl"),
          (try_begin),
            (is_between, "$g_0ad_museum_start_ep", 0, 7),
            (entry_point_get_position, pos5, "$g_0ad_museum_start_ep"),
          (else_try),
            (entry_point_get_position, pos5, 0),
          (try_end),
          (position_set_z_to_ground_level, pos5),
          (agent_set_position, ":pl", pos5),
          # Spawn a personal tour horse 2.8m beside the player for instant mounted/on-foot switching
          (copy_position, pos6, pos5),
          (position_move_x, pos6, 280),
          (position_set_z_to_ground_level, pos6),
          (set_spawn_position, pos6),
          (spawn_horse, "itm_arabian_horse_b", 0),
        (try_end),

        (display_message, "str_0ad_museum_welcome", 0xFFFFDD66),
      ]),
      # [H] Help message
      (0, 0, 0, [(key_clicked, key_h)], [
        (display_message, "str_0ad_museum_help", 0xFF88EEFF),
      ]),
      # [0] Central Triumphal Hub (EP 0)
      (0, 0, 0, [(key_clicked, key_0)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 0),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_0", 0xFF99FF99),
      ]),
      # [5] Zone 1: Macedon (EP 1)
      (0, 0, 0, [(key_clicked, key_5)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 1),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_1", 0xFFFFDD66),
      ]),
      # [6] Zone 2: Persia & Hanging Gardens Water/Foliage (EP 2)
      (0, 0, 0, [(key_clicked, key_6)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 2),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_2", 0xFFFFDD66),
      ]),
      # [7] Zone 3A: Ptolemaic Egypt & Cutout Murals (EP 3)
      (0, 0, 0, [(key_clicked, key_7)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 3),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_3", 0xFFFFDD66),
      ]),
      # [8] Zone 3B: Athens, Sparta & Hellenic City-States (EP 6)
      (0, 0, 0, [(key_clicked, key_8)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 6),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_6", 0xFFFFDD66),
      ]),
      # [9] Zone 4: Naval Warships Drydock & Siege Arsenal (EP 4)
      (0, 0, 0, [(key_clicked, key_9)], [
        (get_player_agent_no, ":pl"),
        (ge, ":pl", 0),
        (agent_is_active, ":pl"),
        (entry_point_get_position, pos5, 4),
        (agent_get_horse, ":h", ":pl"),
        (try_begin),
          (gt, ":h", -1),
          (agent_is_active, ":h"),
          (agent_set_position, ":h", pos5),
        (else_try),
          (agent_set_position, ":pl", pos5),
        (try_end),
        (display_message, "str_0ad_museum_tp_4", 0xFFFFDD66),
      ]),
    ] + common_chariot_triggers,
  ),
{END}"""

START_BTN = f"""{BEGIN}_START
      ("enter_0ad_museum",[],"[Test] 0 A.D. Four-Zone Open-Air Architecture & Naval Museum (175 Props)",
       [(jump_to_menu, "mnu_0ad_open_air_museum")]),
{END}_START
"""

CAMP_BTN = f"""{BEGIN}_CAMP
      ("camp_0ad_museum",[],"[Test] 0 A.D. Four-Zone Open-Air Architecture & Naval Museum (175 Props)",
       [(jump_to_menu, "mnu_0ad_open_air_museum")]),
{END}_CAMP
"""

CHARIOT_LINK_BTN = f"""{BEGIN}_CHARIOT_LINK
     ("pg_0ad_museum", [], "Open 0 A.D. Four-Zone Architecture, Foliage & Naval Museum (175 Props)", [
       (jump_to_menu, "mnu_0ad_open_air_museum"),
     ]),
{END}_CHARIOT_LINK
"""

MENUS_BLOCK = f"""{BEGIN}_MENUS
  ("0ad_open_air_museum", mnf_scale_picture,
   "0 A.D. Classical World Open-Air Museum (175 Props / 253 Materials / 337 DDS)^^All 175 scene props are arranged collision-free across 4 themed avenues around the Central Triumphal Hub.^^In-scene hotkeys: [5] Macedon | [6] Persia & Hanging Gardens | [7] Ptolemaic Egypt | [8] Athens & Sparta | [9] Warships & Siege | [0] Central Chariots | [Tab] Exit.",
   "none",
   [],
   [
     ("z0ad_enter_hub", [], "Enter at Central Triumphal Hub (Golden Quadriga + Fast Horse + 4-Zone Overlook)", [
       (assign, "$g_0ad_museum_start_ep", 0),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_enter_persia", [], "Direct to [Zone 2: Persia & Hanging Gardens] (15 DXT5 Foliage Cutouts + Waterfall + Apadana, 36 Props)", [
       (assign, "$g_0ad_museum_start_ep", 2),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_enter_macedon", [], "Direct to [Zone 1: Macedon Royal Quarter] (Wonder Cypress + Civic Ivy + Theater, 10 Props)", [
       (assign, "$g_0ad_museum_start_ep", 1),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_enter_ptolemy", [], "Direct to [Zone 3A: Ptolemaic Egypt] (Temple Giant-Cane + Cutout Wall Murals + Lighthouse, 111 Props)", [
       (assign, "$g_0ad_museum_start_ep", 3),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_enter_greece", [], "Direct to [Zone 3B: Athens, Sparta & Hellenic City-States] (Propylaea + Gymnasium + Broken Tile Cutouts)", [
       (assign, "$g_0ad_museum_start_ep", 6),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_enter_naval", [], "Direct to [Zone 4: Naval Drydock & Siege Arsenal] (Quinquereme + Trireme Rigging Shrouds + Siege, 18 Props)", [
       (assign, "$g_0ad_museum_start_ep", 4),
       (set_jump_mission, "mt_0ad_open_air_museum"),
       (modify_visitors_at_site, "scn_0ad_open_air_museum"),
       (reset_visitors),
       (set_visitor, 0, "trp_player"),
       (jump_to_scene, "scn_0ad_open_air_museum"),
       (change_screen_mission),
     ]),
     ("z0ad_back_start", [], "Back to New Game Intro", [
       (jump_to_menu, "mnu_start_game_0"),
     ]),
     ("z0ad_back_map", [], "Return to World Map", [
       (change_screen_return),
     ]),
   ]),
{END}_MENUS"""

CNS_MENU_ROWS = {
    "mno_enter_0ad_museum": "[测试] 进入 0 A.D. 古典建筑、水景植被与战舰露天博物馆 (175项全检阅)",
    "mno_camp_0ad_museum": "[测试] 进入 0 A.D. 古典建筑、水景植被与战舰露天博物馆 (175项全检阅)",
    "mno_pg_0ad_museum": "前往 0 A.D. 四大分区古典建筑、树叶镂空与战舰露天博物馆 (175项道具)",
    "menu_0ad_open_air_museum": (
        "0 A.D. 古典世界四大分区露天博物馆 (175 项建筑舰船 / 253 套材质 / 29 套 DXT5 镂空植被水景)"
        "^^全馆围绕中央凯旋十字大道划分为四大主题展区，配备阿拉伯快马与黄金四马战车。"
        "^^场内一键瞬移热键：[5] 马其顿区 | [6] 波斯与空中花园水景区 | [7] 托勒密埃及壁画区 | [8] 雅典斯巴达希腊区 | [9] 战舰干船坞与攻城械区 | [0] 中央战车广场 | [H] 帮助 | [Tab] 退出。"
    ),
    "mno_z0ad_enter_hub": "从【中央凯旋十字广场】入场 (配黄金四马战车 + 镰刀战车 + 阿拉伯骏马，纵览四区)",
    "mno_z0ad_enter_persia": "直达【二区：波斯帝国与空中花园水景植被区】(15种双面镂空树冠 + 半透明瀑布 + 百柱厅 + 翼牛阵，36项)",
    "mno_z0ad_enter_macedon": "直达【一区：马其顿皇家建筑区】(奇观双面柏树 + 市政厅法线常春藤 + 剧场神庙，10项)",
    "mno_z0ad_enter_ptolemy": "直达【三区北翼：托勒密埃及区】(神庙双面芦竹 + 兵营要塞镂空砂岩壁画 + 大灯塔，111项)",
    "mno_z0ad_enter_greece": "直达【三区南翼：雅典卫城、斯巴达与希腊城邦区】(山门 + 体育馆 + 斯巴达神庙 + 破瓦檐口镂空)",
    "mno_z0ad_enter_naval": "直达【四区：古地中海战舰干船坞与攻城械区】(五列桨旗舰 + 三列桨双面绳梯索具 + 撞角龙骨 + 弩炮投石机，18项)",
    "mno_z0ad_back_start": "返回开局界面",
    "mno_z0ad_back_map": "返回大地图",
}

CNS_STRING_ROWS = {
    "str_0ad_museum_welcome": "【0 A.D. 露天博物馆】175 项资产已就绪！瞬移热键：[5]马其顿 [6]波斯空中花园 [7]托勒密埃及 [8]雅典斯巴达 [9]战舰攻城械 [0]中央战车广场 [H]帮助 [Tab]退出",
    "str_0ad_museum_help": "【导览热键】[5]一区马其顿(10) | [6]二区波斯空中花园树叶与瀑布(36) | [7]三区托勒密神庙壁画 | [8]三区雅典斯巴达城邦 | [9]四区战舰干船坞与攻城械(18) | [0]中央黄金战车",
    "str_0ad_museum_tp_0": "已瞬移至【中央凯旋广场】——可按 [F] 骑乘黄金四马凯旋战车、波斯镰刀战车或阿拉伯快马。",
    "str_0ad_museum_tp_1": "已瞬移至【一区：马其顿皇家建筑区】——正前方依次为马其顿奇观(双面柏树)、市政中心(法线常春藤)、剧场与神庙。",
    "str_0ad_museum_tp_2": "已瞬移至【二区：波斯帝国与空中花园水景区】——正前方为空中花园(15种DXT5双面镂空树叶灌木+半透明瀑布)、阿帕达纳百柱厅与拉玛苏翼牛阵。",
    "str_0ad_museum_tp_3": "已瞬移至【三区北翼：托勒密埃及展区】——正前方为托勒密神庙(双面芦竹)、镂空埃及壁画兵营/要塞与亚历山大灯塔奇观。",
    "str_0ad_museum_tp_6": "已瞬移至【三区南翼：雅典、斯巴达与泛希腊城邦区】——正前方为雅典卫城山门、体育馆、斯巴达神庙与残缺屋瓦镂空畜栏。",
    "str_0ad_museum_tp_4": "已瞬移至【四区：战舰干船坞与攻城械区】——正前方为弩炮/投石机阵，后排为五列桨巨舰与三列桨战舰(双面桅杆绳梯索具+水下青铜撞角全展示)。",
}


def main():
    # 1. module_strings.py
    st = strip_block(read_ms("module_strings.py"))
    st = insert_before_last_bracket(st, STRINGS_BLOCK)
    write_ms("module_strings.py", st)

    # 2. module_scenes.py
    sc = strip_block(read_ms("module_scenes.py"))
    sc = insert_before_last_bracket(sc, SCENES_BLOCK)
    write_ms("module_scenes.py", sc)

    # 3. module_mission_templates.py
    mt = strip_block(read_ms("module_mission_templates.py"))
    mt = insert_before_last_bracket(mt, MISSION_BLOCK)
    write_ms("module_mission_templates.py", mt)

    # 4. module_game_menus.py
    gm = strip_block(read_ms("module_game_menus.py"), "_START")
    gm = strip_block(gm, "_CAMP")
    gm = strip_block(gm, "_CHARIOT_LINK")
    gm = strip_block(gm, "_MENUS")

    a1 = '("go_back",[],"Go back",'
    assert a1 in gm, "go_back anchor not found in mnu_start_game_0"
    gm = gm.replace(a1, START_BTN + "      " + a1, 1)

    a2 = '("camp_action",[],"Take an action.",'
    assert a2 in gm, "camp_action anchor not found in mnu_camp"
    gm = gm.replace(a2, CAMP_BTN + "      " + a2, 1)

    a3 = '("pg_back_start", [], "Back to New Game Intro",'
    if a3 in gm:
        gm = gm.replace(a3, CHARIOT_LINK_BTN + "     " + a3, 1)

    gm = insert_before_last_bracket(gm, MENUS_BLOCK)
    write_ms("module_game_menus.py", gm)

    # 5. Simplified Chinese CSVs
    upsert_cns_csv("game_menus.csv", CNS_MENU_ROWS)
    upsert_cns_csv("game_strings.csv", CNS_STRING_ROWS)
    print("[OK] Installed 0 A.D. Open-Air Museum into module_system + languages/cns (menus + strings)")


if __name__ == "__main__":
    main()
