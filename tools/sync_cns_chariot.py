#!/usr/bin/env python3
"""Append/refresh Simplified Chinese translations for the Chariot System in languages/cns/*.csv."""
import pathlib

MOD_DIR = pathlib.Path(__file__).resolve().parent.parent
CNS_DIR = MOD_DIR / "languages" / "cns"

ITEM_ROWS = {
    "itm_chariot_biga_red": "红队双马战车 (Biga Russata)",
    "itm_chariot_biga_red_pl": "红队双马战车",
    "itm_chariot_biga_blue": "蓝队双马战车 (Biga Veneta)",
    "itm_chariot_biga_blue_pl": "蓝队双马战车",
    "itm_chariot_quadriga_gold": "黄金四马凯旋战车 (Quadriga Triumphalis)",
    "itm_chariot_quadriga_gold_pl": "黄金四马凯旋战车",
    "itm_chariot_persian_scythed": "波斯镰刀双马战车",
    "itm_chariot_persian_scythed_pl": "波斯镰刀双马战车",
    "itm_chariot_heavy_scythed_quadriga": "高加米拉重型四马镰刀战车",
    "itm_chariot_heavy_scythed_quadriga_pl": "高加米拉重型四马镰刀战车",
    "itm_chariot_scythian_armored": "斯基泰装甲镰刀战车",
    "itm_chariot_scythian_armored_pl": "斯基泰装甲镰刀战车",
    "itm_chariot_celtic": "凯尔特战车",
    "itm_chariot_celtic_pl": "凯尔特战车",
    "itm_wagon_ox_heavy": "重型双牛四轮战车/篷车",
    "itm_wagon_ox_heavy_pl": "重型双牛四轮战车",
    "itm_wagon_covered_caravan": "带篷商队四轮大车",
    "itm_wagon_covered_caravan_pl": "带篷商队四轮大车",
    "itm_chariot_wd_spiked": "铆钉刺轮战车 (WD9)",
    "itm_chariot_wd_spiked_pl": "铆钉刺轮战车",
    "itm_chariot_wd_classic": "经典雄狮战车 (WD9)",
    "itm_chariot_wd_classic_pl": "经典雄狮战车",
    "itm_chariot_zhanguo_chu": "楚式三马独辀战车 (战国七雄)",
    "itm_chariot_zhanguo_chu_pl": "楚式三马独辀战车",
    "itm_coach_1866_stagecoach": "1866 西部四马驿马车",
    "itm_coach_1866_stagecoach_pl": "1866 西部四马驿马车",
    "itm_wagon_1866_prisoner": "1866 西部双马铁笼囚车",
    "itm_wagon_1866_prisoner_pl": "1866 西部双马铁笼囚车",
    "itm_wagon_acwr_covered": "南北战争双马篷布货车",
    "itm_wagon_acwr_covered_pl": "南北战争双马篷布货车",
    "itm_wagon_acwr_supply": "南北战争双马平板补给车",
    "itm_wagon_acwr_supply_pl": "南北战争双马平板补给车",
    "itm_moto_harley_flames": "火焰哈雷重机摩托 (大灾变)",
    "itm_moto_harley_flames_pl": "火焰哈雷重机摩托",
    "itm_moto_bmw_panzer": "赏金猎人重型摩托 (大灾变)",
    "itm_moto_bmw_panzer_pl": "赏金猎人重型摩托",
    "itm_car_pontiac_gto": "1970 庞蒂克 GTO 肌肉跑车 (大灾变)",
    "itm_car_pontiac_gto_pl": "1970 庞蒂克 GTO 肌肉跑车",
    "itm_car_jeep_military": "现代军用敞篷吉普 (大灾变)",
    "itm_car_jeep_military_pl": "现代军用敞篷吉普",
    "itm_truck_pickup_raider": "现代改装皮卡 (大灾变)",
    "itm_truck_pickup_raider_pl": "现代改装皮卡",
    "itm_apc_modern_wheeled": "现代多轮步兵战车 APC (大灾变)",
    "itm_apc_modern_wheeled_pl": "现代多轮步兵战车",
}

TROOP_ROWS = {
    "trp_persian_scythed_charioteer": "波斯重型镰刀战车手",
    "trp_persian_scythed_charioteer_pl": "波斯重型镰刀战车手",
    "trp_persian_chariot_archer": "不死军战车弓箭手",
    "trp_persian_chariot_archer_pl": "不死军战车弓箭手",
    "trp_hellenic_royal_charioteer": "希腊皇家战车御手",
    "trp_hellenic_royal_charioteer_pl": "希腊皇家战车御手",
    "trp_hellenic_chariot_javelineer": "希腊战车标枪手",
    "trp_hellenic_chariot_javelineer_pl": "希腊战车标枪手",
    "trp_celtic_war_charioteer": "凯尔特战车勇士",
    "trp_celtic_war_charioteer_pl": "凯尔特战车勇士",
    "trp_spiked_war_charioteer": "刺轮重装战车手",
    "trp_spiked_war_charioteer_pl": "刺轮重装战车手",
    "trp_ox_war_wagon_commander": "重型牛车战阵车长",
    "trp_ox_war_wagon_commander_pl": "重型牛车战阵车长",
    "trp_hippodrome_auriga_1": "红队御手 (Russata)",
    "trp_hippodrome_auriga_2": "蓝队御手 (Veneta)",
    "trp_hippodrome_auriga_3": "绿队御手 (Prasina)",
    "trp_hippodrome_auriga_4": "白队御手 (Albata)",
    "trp_hippodrome_auriga_5": "金队御手 (Aurata)",
    "trp_hippodrome_auriga_6": "波斯紫队御手 (Purpurea)",
    "trp_chu_warring_states_charioteer": "楚国三马战车车左",
    "trp_chu_warring_states_charioteer_pl": "楚国三马战车车左",
    "trp_western_stagecoach_driver": "西部四马驿马车车夫",
    "trp_western_stagecoach_driver_pl": "西部四马驿马车车夫",
    "trp_wasteland_raider_driver": "废土飞车党车手",
    "trp_wasteland_raider_driver_pl": "废土飞车党车手",
}

MENU_ROWS = {
    "mno_enter_chariot_test": "[测试] 进入跨时代载具综合测试场 / 奥林匹亚竞速",
    "mno_camp_chariot_test": "[测试] 进入跨时代载具综合测试场 / 奥林匹亚竞速",
    "menu_chariot_proving_grounds": "战车与跨时代载具综合测试场^^支持 22 款可驾驶载具：古典战车牛车、战国楚车、1866/南北战争驿车货车、大灾变现代摩托/跑车/吉普/皮卡/步兵战车，以及 PF 挂接推车、多人同乘射击与奥林匹亚竞速。",
    "mno_pg_sandbox": "进入综合沙盒测试场 (22辆载具 + PF挂接车 + 碾压靶阵 + AI巡逻车)",
    "mno_pg_mountain": "进入山地起伏地形物理测试场 (22辆载具 + 坡道地形碰撞测试)",
    "mno_pg_race": "奥林匹亚大竞技场 7 车竞速赛 (自选座驾)",
    "mno_pg_battle": "高加米拉战车会战 (4v4 镰刀战车 + 弓手同乘 vs 步兵方阵)",
    "mno_pg_equip": "将全部 22 种跨时代载具道具与弓弩标枪发放到玩家物品栏",
    "mno_pg_back_start": "返回开局界面",
    "mno_pg_back_map": "返回大地图",
    "menu_chariot_race_pick": "请选择参加奥林匹亚 3 圈竞速赛的座驾 (6 名 AI 对手)：",
    "mno_rp_red": "红队双马战车 (Biga Russata)",
    "mno_rp_gold": "黄金四马凯旋战车 (Quadriga Triumphalis)",
    "mno_rp_persia": "波斯镰刀双马战车",
    "mno_rp_heavy": "高加米拉重型四马镰刀战车",
    "mno_rp_spiked": "铆钉刺轮战车 (WD9)",
    "mno_rp_celtic": "凯尔特战车 (Imperia)",
    "mno_rp_chu": "楚式三马独辀战车 (战国七雄)",
    "mno_rp_stagecoach": "1866 西部四马驿马车",
    "mno_rp_harley": "火焰哈雷重机摩托 (大灾变)",
    "mno_rp_gto": "1970 庞蒂克 GTO 肌肉跑车 (大灾变)",
    "mno_rp_back": "返回",
}


def upsert_csv(filename: str, rows: dict):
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
    print(f"[CNS] Updated {filename} ({len(rows)} keys)")


if __name__ == "__main__":
    upsert_csv("item_kinds.csv", ITEM_ROWS)
    upsert_csv("troops.csv", TROOP_ROWS)
    upsert_csv("game_menus.csv", MENU_ROWS)
