# Alexander_WB

An Alexander the Great–themed mod development repository for **Mount & Blade: Warband**. The current build focuses on **chariot system integration**, **0 A.D. derived 3D/texture assets**, and an automated build-and-verification pipeline.

> **Status**: Early prototype / initial development stage (`main` branch; no playable Release published yet).

## Features

- **Chariot System Prototype**: Automated asset packaging, `module_system` code injection, and test scene generation for chariots.
- **0 A.D. Asset Integration**: Configured resource packs for Macedon, Persia, Ptolemaic Greek, and ships/siege engines, plus a museum showcase scene injector.
- **Automated Build & Localization Sync**: Single-entry `build.sh` pipeline covering asset build, code injection, module compilation, Simplified Chinese (`cns`) text syncing, and module verification.

## Repository Structure

```text
Alexander_WB/
├── build.sh                  # End-to-end build, injection, compilation, and verification script
├── module.ini                # Primary Warband module configuration (loads 8 custom BRF packs)
├── module_fast.ini           # Fast/debug configuration variant
├── CREDITS_0AD_SA30.txt      # Attribution & CC BY-SA 3.0 compliance notes for 0 A.D. assets
├── tools/                    # Custom Python automation scripts
│   ├── build_chariot_assets.py       # Builds chariot BRF / texture / sound packs
│   ├── install_chariot_module.py     # Injects chariot logic into module_system
│   ├── install_0ad_museum.py         # Injects 0 A.D. museum logic into module_system
│   ├── inject_chariot_test_scenes.py # Injects chariot test scenes
│   ├── inject_0ad_museum_scene.py    # Injects 0 A.D. museum showcase scene
│   ├── sync_cns_chariot.py           # Syncs Simplified Chinese (cns) chariot strings
│   └── verify_chariot_module.py      # Post-build module integrity verification
├── module_system/            # Standard Warband Module System source (ID_*.py / module_*.py / process_*.py)
├── languages/                # Localization folders (12 locales including cns, cnt, de, fr, etc.)
├── Data/                     # Module data directory
└── SceneObj/                 # Scene object files (*.sco binaries are gitignored)
