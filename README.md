# Dexed — Zynthian Touch Widget (`dexed.zyngui`)

Standalone LV2 `zyngui:widget` extension bundle for **Dexed** (`https://github.com/dcoredump/dexed.lv2`), built on `zyngui.zynthian_widget_touch.ZynthianTouchWidget`.

## Highlights
- 6 custom sections (`Algo`, `Osc`, `Env`, `Scale`, `LFO`, `Filter`) with real 4-encoder subpages for all 6 DX7 operators.
- Full Zynthianic touch-less navigation:
  - `Short UP / DOWN` steps through all subpages across sections.
  - `Bold UP / DOWN` and `ALT + LEFT / RIGHT` jump between top-level sections.
  - `LEFT / RIGHT` (ALT off) stays untouched for chain navigation.
- Remaining Dexed parameters are automatically deduplicated into a `More` section rendered via the default fallback touch screen (no `A` toggle).
- Cleanly restores original `ctrl_screens_dict` when *Custom GUI Widget* is disabled.

## Testing
```bash
ZYNTHIAN_UI_DIR=/home/demetry/projects/zynthian-ui python3 -m unittest discover -s tests -v
```
