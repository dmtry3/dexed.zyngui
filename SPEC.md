# Widget for Dexed: specification

- **Plugin**: Dexed `<https://github.com/dcoredump/dexed.lv2>` (Instrument / FM Synthesizer)
- **Widget**: `zynthian_widget_dexed` · UI URI `http://zynthian.org/plugins/zyngui/user/dexed#dexed` · user widget (`lv2-widgets`)
- **Bundle**: `dexed.zyngui.lv2`
- **Repository**: `https://github.com/dmtry3/dexed.zyngui`
- **License**: GPL-3.0-or-later
- **Catalog package**: `Widgets/Dexed UI` (zynthian-packages PR: pending)

## Data available (output control ports)

Dexed exposes no LV2 output control ports for visualization. The widget visualizes and edits the plugin's input control parameters directly via `ZynthianTouchWidget`.

## Widget design

- **Base class**: `zyngui.zynthian_widget_touch.ZynthianTouchWidget` (full-height, `MULTI_INSTANCE = True`).
- **Palette**: Studio dark theme with recessed sub-bars, amber/cyan carrier/modulator accents, and shaded envelope/filter curves.
- **Top-level sections** (6 custom + automatic `More` fallback):
  - **Algo**: Authentic 32-algorithm DX7 FM topology diagram (carriers, modulators, feedback loop) + 6 vertical operator level faders.
  - **Osc**: Per-operator tuning (Coarse, Fine, Detune, Osc Mode) for OP1–OP6.
  - **Env**: 4-stage DX7 Rate/Level envelope curve and sliders for OP1–OP6.
  - **Scale**: Keyboard level scaling (Break Point, Left/Right Depth & Curve) and rate scaling for OP1–OP6.
  - **LFO**: LFO waveform icons, speed/delay/depth/sync, pitch modulation sensitivity, and 4-stage pitch envelope.
  - **Filter**: Interactive SVF Cutoff/Resonance response curve, Master Out, Feedback, Transpose, Engine mode, and system controls.
  - **More**: Automatically deduplicates all remaining Dexed parameters into compact 4-encoder fallback pages.
- **Header toggle**: `ECO` caps polyphony to 8 voices on Raspberry Pi and restores the original voice count when toggled off.
- **Navigation**:
  - `Short UP / DOWN`: steps through every subpage across sections without wrapping.
  - `Bold UP / DOWN` or `ALT + LEFT / RIGHT`: jumps between top-level sections.
  - `Short SELECT + Encoder 4`: direct page selection.
  - `LEFT / RIGHT` (ALT off): untouched for chain navigation.
- **Lifecycle**: Restores original `ctrl_screens_dict` cleanly when *Custom GUI Widget* is disabled; zero idle canvas redraws when values are unchanged.

## Help page

`dexed.zyngui.lv2/zynthian_widget_dexed.html` — plain HTML fragment documenting navigation, all 6 sections + `More`, and the `ECO` voice-cap toggle.

## Open questions / release checklist

- [x] Capture fresh 800×480 screenshot on Zynthian (`zyn_device.sh shot` → `zyn_device.sh package . <png>`) into `package/Art/zui_control_widget_dexed.png`.
- [ ] Push repository to `https://github.com/dmtry3/dexed.zyngui` and tag `v0.1.0`.
- [ ] Run `tools/package_pr.py v0.1.0 --dry-run` and submit PR to `zynthian/zynthian-packages` (`Widgets/Dexed UI`).
