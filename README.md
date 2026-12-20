# Dexed UI

Touch workstation widget for the **Dexed** FM Synthesizer LV2 plugin (`https://github.com/dcoredump/dexed.lv2`): a `zyngui:widget` extension bundle (`dexed.zyngui.lv2`), installed in `/zynthian/zynthian-plugins/lv2-widgets`.

## Highlights
- **6 custom sections** (`Algo`, `Osc`, `Env`, `Scale`, `LFO`, `Filter`) with real 4-encoder subpages for all 6 DX7 operators.
- **Authentic 32-algorithm DX7 FM diagram** showing carriers, modulators, and feedback loop alongside 6 vertical operator level faders.
- **Visual touch controls**: DX7 4-stage Rate/Level envelope curve, interactive SVF Cutoff/Resonance response curve, LFO waveform icons, and bipolar Transpose.
- **Full Zynthianic navigation**:
  - `Short UP / DOWN` steps through all subpages across sections.
  - `Bold UP / DOWN` and `ALT + LEFT / RIGHT` jump between top-level sections.
  - `Short SELECT + Encoder 4` browses and selects any page directly.
  - `LEFT / RIGHT` (ALT off) stays untouched for chain navigation.
- **ECO toggle**: caps polyphony to 8 voices on Raspberry Pi and restores the preset's original voice count when toggled off.
- **Automatic `More` section**: remaining Dexed parameters are deduplicated into 4-encoder fallback pages.
- **Clean teardown**: restores original `ctrl_screens_dict` when *Custom GUI Widget* is disabled.

## Installation
Install **Dexed UI** from Zynthian Webconf (*Packages → Widgets*), or copy `dexed.zyngui.lv2` into `/zynthian/zynthian-plugins/lv2-widgets/` and touch `/zynthian/config/lv2.stamp`.

## Testing
```bash
ZYNTHIAN_UI_DIR=/home/demetry/projects/zynthian-ui python3 -m unittest discover -s tests -v
```

## Publishing a release
```bash
git tag v0.1.0 && git push --tags
python3 tools/package_pr.py v0.1.0 --dry-run
```

## License
GPL-3.0-or-later. See [LICENSE](LICENSE).
