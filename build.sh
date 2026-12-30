#!/usr/bin/env bash
set -euo pipefail

MOD_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$MOD_DIR"

echo "=== [1/4] Building Chariot BRF / Texture / Sound Asset Pack ==="
python3 tools/build_chariot_assets.py

echo "=== [2/4] Installing Modular Chariot & 0 A.D. Museum Code into module_system ==="
python3 tools/install_chariot_module.py
python3 tools/install_0ad_museum.py
python3 /agent_data/Projects/Alexander_Dev/tools/apply_4fixes_module.py

echo "=== [3/4] Compiling Warband Module System ==="
(
  cd module_system
  # Bootstrap ID headers cleanly before process_init imports module_troops / module_mission_templates
  python3 -B -c "
import sys; sys.path.insert(0, '.')
from process_common import convert_to_identifier
for mname, arr, pfx, fn in [
    ('module_items', 'items', 'itm_', 'ID_items.py'),
    ('module_scene_props', 'scene_props', 'spr_', 'ID_scene_props.py'),
    ('module_animations', 'animations', 'anim_', 'ID_animations.py'),
    ('module_sounds', 'sounds', 'snd_', 'ID_sounds.py'),
    ('module_scenes', 'scenes', 'scn_', 'ID_scenes.py'),
    ('module_troops', 'troops', 'trp_', 'ID_troops.py'),
]:
    mod = __import__(mname)
    with open(fn, 'w') as f:
        for i, e in enumerate(getattr(mod, arr)):
            f.write(f'{pfx}{convert_to_identifier(e[0])} = {i}\n')
print('[ID Bootstrap] Refreshed items/scene_props/animations/sounds/scenes/troops ID headers')
"
  for step in \
    process_init.py \
    process_global_variables.py \
    process_strings.py \
    process_skills.py \
    process_music.py \
    process_animations.py \
    process_meshes.py \
    process_sounds.py \
    process_skins.py \
    process_map_icons.py \
    process_factions.py \
    process_items.py \
    process_scenes.py \
    process_troops.py \
    process_particle_sys.py \
    process_scene_props.py \
    process_tableau_materials.py \
    process_presentations.py \
    process_party_tmps.py \
    process_parties.py \
    process_quests.py \
    process_info_pages.py \
    process_scripts.py \
    process_mission_tmps.py \
    process_game_menus.py \
    process_simple_triggers.py \
    process_dialogs.py \
    process_global_variables_unused.py \
    process_postfx.py
  do
    python3 -B "$step"
  done
)

echo "=== [4/4] Injecting Test Scenes (.sco), Syncing CNS & Running Verification ==="
python3 tools/inject_chariot_test_scenes.py
python3 tools/inject_0ad_museum_scene.py
python3 tools/inject_alex_vertical_slice_scenes.py
python3 tools/sync_cns_chariot.py
python3 tools/verify_chariot_module.py
python3 /agent_data/Projects/Alexander_Dev/tools/verify_4fixes.py
