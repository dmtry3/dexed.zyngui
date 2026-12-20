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

- **Base class**: `zyngui.zynthian_widget_touch.ZynthianTouchWidget` (full-height, `MULTI_INSTANCE = True`, `SLIDER_CAP_STYLE = "rect"`, `SHOW_ENCODER_BADGES = False`).
- **Palette & controls**: Yamaha DX7 graphite-slate hardware palette (`#15181c` / `#21262d`) with emerald-teal accent (`#2ecc9a`), steel-blue modulators (`#5aa8f5`), amber feedback (`#e8a838`), and dark emerald LCD displays (`#0e1715`) for Algo and Env graphs. Inherits unified beveled cards, ticked grooves, rectangular metallic fader caps, LED toggles (no dark OFF backing), rectangular selectors, and subtle active-encoder rail/outline (`0.52` / `0.10`) directly from `ZynthianTouchWidget`.
- **Top-level sections** (6 custom + automatic 8-control `More` fallback):
  - **Algo**: Authentic 32-algorithm DX7 FM topology diagram in emerald LCD (carriers, modulators, feedback loop, mini operator level bars) + rectangular algorithm stepper + 6 vertical operator level faders.
  - **Osc**: Dense 8-control Active-Quad per-operator screen (Tune + Mode) for OP1–OP6.
  - **Env**: 4-stage DX7 Rate/Level LCD envelope curve (`L1`–`L4`) + 8-control Active-Quad sliders (Rates + Levels) for OP1–OP6.
  - **Scale**: Dense 8-control Active-Quad keyboard level/rate scaling (Depth + Curve) for OP1–OP6.
  - **LFO**: 3 tabs — `Main` (speed/delay/mod depths), `Mode` (crisp single-cycle LFO waveform tiles, Key Sync, Pitch Sens, bipolar Transpose), and 8-control Active-Quad `Pitch EG` (Pitch R1–R4 + L1–L4).
  - **Filter**: Interactive SVF Cutoff/Resonance response curve (with active-encoder highlight), Master Out, Feedback, and System settings.
  - **More**: Automatically deduplicates remaining Dexed parameters into **8-control Active-Quad tabbed screens** (`More 1–2 | More 3`); tapping any control in the second column binds the 4 physical encoders to that quad.
- **Header toggle**: Hardware LED `ECO` button (`draw_led_pill`) caps polyphony to 8 voices on Raspberry Pi and restores the original voice count when toggled off.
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
