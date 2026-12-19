# ******************************************************************************
# ZYNTHIAN PROJECT: Zynthian GUI
#
# Dexed Touch Widget built on zyngui.zynthian_widget_touch.ZynthianTouchWidget
#
# Copyright (C) 2026 dmtry3 / Zynthian Contributors
#
# ******************************************************************************

"""Dexed LV2 widget built on Zynthian's ZynthianTouchWidget base class.

Features:
- 6 custom sections with real subpages for all 6 DX7 operators
- Zynthianic navigation (Short/Bold UP/DOWN, ALT+LEFT/RIGHT, no double-press)
- Deduplicated remaining Dexed parameters rendered via automatic fallback screen
- Clean ctrl_screens_dict restoration when Custom GUI Widget is disabled
"""

import re

from zyngui.zynthian_widget_touch import (
    TouchSection,
    TouchSubpage,
    ZynthianTouchWidget,
    format_zctrl_value,
    zctrl_norm,
)

MULTI_INSTANCE = True

TAB_ACCENTS = {
    "Algo": "#4dabf7",
    "Osc": "#cc5de8",
    "Env": "#51cf66",
    "Scale": "#ffd43b",
    "LFO": "#38d9a9",
    "Filter": "#ff922b",
}

# Compact DX7 algorithm carrier masks (operators 1..6, 1-indexed)
DX7_CARRIERS = {
    1: (1, 3), 2: (1, 3), 3: (1, 4), 4: (1, 4),
    5: (1, 3, 5), 6: (1, 3, 5), 7: (1, 3), 8: (1, 3),
    9: (1, 3), 10: (1, 4), 11: (1, 4), 12: (1, 3),
    13: (1, 3), 14: (1, 3), 15: (1, 3), 16: (1,),
    17: (1,), 18: (1,), 19: (1, 4, 5), 20: (1, 2, 4),
    21: (1, 2, 4, 5), 22: (1, 3, 4, 5), 23: (1, 2, 4, 5), 24: (1, 2, 3, 4, 5),
    25: (1, 2, 3, 4, 5), 26: (1, 2, 4), 27: (1, 2, 4), 28: (1, 3, 6),
    29: (1, 2, 3, 5), 30: (1, 2, 3, 6), 31: (1, 2, 3, 4, 5), 32: (1, 2, 3, 4, 5, 6),
}


def _norm_key(text):
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


class zynthian_widget_dexed(ZynthianTouchWidget):
    """Dexed FM Synth widget built on ZynthianTouchWidget."""

    def __init__(self, parent):
        super().__init__(parent)
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        self.op_idx = 0
        self.eco_on = False
        self._eco_backup = {}

    # ------------------------------------------------------------------
    # Controller Resolution & Declarative Section Map
    # ------------------------------------------------------------------

    def _index_controllers(self):
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        if not self.processor:
            return
        cdict = getattr(self.processor, "controllers_dict", None) or {}
        for sym, z in cdict.items():
            self._ctrl_by_sym[sym] = z
            self._ctrl_by_norm[_norm_key(sym)] = z
            for attr in ("symbol", "name", "short_name"):
                v = getattr(z, attr, None)
                if v:
                    self._ctrl_by_norm.setdefault(_norm_key(v), z)

    def _get_zctrl(self, key):
        z = self._ctrl_by_sym.get(key)
        if z is not None:
            return z
        return self._ctrl_by_norm.get(_norm_key(key))

    def _resolve_items(self, items):
        ctrls = []
        for sym, short_lbl in items:
            z = self._get_zctrl(sym)
            if z is not None:
                z.short_name = short_lbl
                ctrls.append(z)
        return ctrls

    def _build_sections(self):
        algo_subs = [
            TouchSubpage(
                title="Algo: Main",
                label="Main",
                controls=self._resolve_items([
                    ("algorithm_num", "Algorithm"),
                    ("feedback", "Feedback"),
                    ("transpose", "Transpose"),
                    ("master_tune", "MasterTune"),
                ]),
                meta={"section": "Algo", "bank": 0},
            ),
            TouchSubpage(
                title="Algo: OP1-4",
                label="OP 1-4",
                controls=self._resolve_items([
                    ("op1_operator_output_level", "OP1 Level"),
                    ("op2_operator_output_level", "OP2 Level"),
                    ("op3_operator_output_level", "OP3 Level"),
                    ("op4_operator_output_level", "OP4 Level"),
                ]),
                meta={"section": "Algo", "bank": 1},
            ),
            TouchSubpage(
                title="Algo: OP5-6",
                label="OP 5-6/Flt",
                controls=self._resolve_items([
                    ("op5_operator_output_level", "OP5 Level"),
                    ("op6_operator_output_level", "OP6 Level"),
                    ("cutoff", "Cutoff"),
                    ("resonance", "Resonance"),
                ]),
                meta={"section": "Algo", "bank": 2},
            ),
        ]

        osc_subs = [
            TouchSubpage(
                title=f"Osc: OP{oi}",
                label=f"OP{oi}",
                controls=self._resolve_items([
                    (f"op{oi}_operator_output_level", f"OP{oi} Level"),
                    (f"op{oi}_osc_freq_coarse", f"OP{oi} Coarse"),
                    (f"op{oi}_osc_freq_fine", f"OP{oi} Fine"),
                    (f"op{oi}_osc_detune", f"OP{oi} Detune"),
                ]),
                meta={"section": "Osc", "op": oi - 1},
            )
            for oi in range(1, 7)
        ]

        env_subs = []
        for oi in range(1, 7):
            env_subs.append(
                TouchSubpage(
                    title=f"Env: OP{oi} R",
                    label=f"OP{oi} R",
                    controls=self._resolve_items([
                        (f"op{oi}_eg_rate_1", f"OP{oi} R1"),
                        (f"op{oi}_eg_rate_2", f"OP{oi} R2"),
                        (f"op{oi}_eg_rate_3", f"OP{oi} R3"),
                        (f"op{oi}_eg_rate_4", f"OP{oi} R4"),
                    ]),
                    meta={"section": "Env", "op": oi - 1, "bank": 0},
                )
            )
            env_subs.append(
                TouchSubpage(
                    title=f"Env: OP{oi} L",
                    label=f"OP{oi} L",
                    controls=self._resolve_items([
                        (f"op{oi}_eg_level_1", f"OP{oi} L1"),
                        (f"op{oi}_eg_level_2", f"OP{oi} L2"),
                        (f"op{oi}_eg_level_3", f"OP{oi} L3"),
                        (f"op{oi}_eg_level_4", f"OP{oi} L4"),
                    ]),
                    meta={"section": "Env", "op": oi - 1, "bank": 1},
                )
            )

        scale_subs = [
            TouchSubpage(
                title=f"Scale: OP{oi}",
                label=f"OP{oi}",
                controls=self._resolve_items([
                    (f"op{oi}_kbd_lev_scl_brk_pt", f"OP{oi} BreakPt"),
                    (f"op{oi}_kbd_lev_scl_lft_depth", f"OP{oi} L Depth"),
                    (f"op{oi}_kbd_lev_scl_rht_depth", f"OP{oi} R Depth"),
                    (f"op{oi}_kbd_rate_scaling", f"OP{oi} RateScl"),
                ]),
                meta={"section": "Scale", "op": oi - 1},
            )
            for oi in range(1, 7)
        ]

        lfo_subs = [
            TouchSubpage(
                title="LFO: Main",
                label="Main",
                controls=self._resolve_items([
                    ("lfo_speed", "LFO Speed"),
                    ("lfo_delay", "LFO Delay"),
                    ("lfo_pitch_mod_depth", "Pitch Mod"),
                    ("lfo_amp_mod_depth", "Amp Mod"),
                ]),
                meta={"section": "LFO", "bank": 0},
            ),
            TouchSubpage(
                title="LFO: Mode",
                label="Mode",
                controls=self._resolve_items([
                    ("lfo_waveform", "LFO Wave"),
                    ("lfo_sync", "LFO Sync"),
                    ("pitch_mod_sensitivity", "Pitch Sens"),
                    ("transpose", "Transpose"),
                ]),
                meta={"section": "LFO", "bank": 1},
            ),
            TouchSubpage(
                title="LFO: Pitch R",
                label="Pitch R",
                controls=self._resolve_items([
                    ("pitch_eg_rate_1", "Pitch R1"),
                    ("pitch_eg_rate_2", "Pitch R2"),
                    ("pitch_eg_rate_3", "Pitch R3"),
                    ("pitch_eg_rate_4", "Pitch R4"),
                ]),
                meta={"section": "LFO", "bank": 2},
            ),
            TouchSubpage(
                title="LFO: Pitch L",
                label="Pitch L",
                controls=self._resolve_items([
                    ("pitch_eg_level_1", "Pitch L1"),
                    ("pitch_eg_level_2", "Pitch L2"),
                    ("pitch_eg_level_3", "Pitch L3"),
                    ("pitch_eg_level_4", "Pitch L4"),
                ]),
                meta={"section": "LFO", "bank": 3},
            ),
        ]

        flt_subs = [
            TouchSubpage(
                title="Filter: Main",
                label="Filter",
                controls=self._resolve_items([
                    ("cutoff", "Cutoff"),
                    ("resonance", "Resonance"),
                    ("output", "Master Out"),
                    ("feedback", "Feedback"),
                ]),
                meta={"section": "Filter", "bank": 0},
            ),
            TouchSubpage(
                title="Filter: Sys",
                label="System",
                controls=self._resolve_items([
                    ("algorithm_num", "Algorithm"),
                    ("engine", "Engine"),
                    ("number_of_voices", "Voices"),
                    ("pitch_bend_range", "PB Range"),
                ]),
                meta={"section": "Filter", "bank": 1},
            ),
        ]

        return [
            TouchSection("Algo", TAB_ACCENTS["Algo"], algo_subs),
            TouchSection("Osc", TAB_ACCENTS["Osc"], osc_subs),
            TouchSection("Env", TAB_ACCENTS["Env"], env_subs),
            TouchSection("Scale", TAB_ACCENTS["Scale"], scale_subs),
            TouchSection("LFO", TAB_ACCENTS["LFO"], lfo_subs),
            TouchSection("Filter", TAB_ACCENTS["Filter"], flt_subs),
        ]

    def on_processor_changed(self, processor):
        self._index_controllers()

    def build_sections(self):
        return self._build_sections()

    def on_page_selected(self, sec_idx, sub_idx, subpage):
        op = subpage.meta.get("op")
        if op is not None:
            self.op_idx = op

    # ------------------------------------------------------------------
    # ECO CPU Tamer
    # ------------------------------------------------------------------

    def _toggle_eco(self):
        z_v = self._get_zctrl("number_of_voices")
        if self.eco_on:
            for sym, val in self._eco_backup.items():
                z = self._get_zctrl(sym)
                if z is not None:
                    z.set_value(val, send=True)
            self._eco_backup.clear()
            self.eco_on = False
            return
        if z_v is not None:
            cur = getattr(z_v, "value", 16)
            if cur > 8:
                self._eco_backup["number_of_voices"] = cur
                z_v.set_value(8, send=True)
        self.eco_on = True

    def on_custom_press(self, kind, payload, event):
        if kind == "eco":
            self._toggle_eco()
            return True
        return False

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def state_snapshot(self):
        return (super().state_snapshot(), self.op_idx, self.eco_on)

    def draw_frame(self):
        w, h = self.width, self.height
        if w < 80 or h < 60:
            return
        pad = 6
        gap = 6
        hdr_h = self.header_height()
        eco_col = "#51cf66" if self.eco_on else self.pal["border"]
        self.draw_header_tabs(
            pad,
            pad,
            w - pad,
            pad + hdr_h,
            right_slot=(48, "ECO", self.eco_on, eco_col, "eco", None),
            gap=gap,
        )
        body_y0 = pad + hdr_h + gap
        if self.is_fallback_page:
            self.draw_fallback_page(pad, body_y0, w - pad, h - pad)
        else:
            self.draw_custom_body(pad, body_y0, w - pad, h - pad)

    def draw_custom_body(self, x0, y0, x1, y1):
        if not (0 <= self.active_section_idx < len(self._sections)):
            self.draw_fallback_page(x0, y0, x1, y1)
            return
        sec = self._sections[self.active_section_idx]
        accent = sec.accent or self.pal["accent"]
        gap = 6
        sub_h = 34

        if sec.title == "Algo":
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self._draw_algo_body(x0, y0 + sub_h + gap, x1, y1, accent)
        elif sec.title == "Filter" and self.active_subpage_idx == 0:
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self._draw_filter_body(x0, y0 + sub_h + gap, x1, y1, accent)
        elif sec.title == "Env":
            self._draw_env_body(x0, y0, x1, y1, accent)
        else:
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self.draw_fallback_page(
                x0, y0 + sub_h + gap, x1, y1, page_title=self.active_page_title
            )

    def _draw_algo_body(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 8
        mid_x = x0 + (x1 - x0) * 0.44

        c.create_rectangle(
            x0, y0, mid_x, y1, fill=self.pal["panel"], outline=self.pal["border"], width=1
        )
        z_alg = self._get_zctrl("algorithm_num")
        alg_num = max(1, min(32, int(round(1 + zctrl_norm(z_alg) * 31)))) if z_alg else 1
        carriers = DX7_CARRIERS.get(alg_num, (1,))
        c.create_text(
            (x0 + mid_x) * 0.5,
            y0 + 16,
            text=f"DX7 Algorithm {alg_num}",
            fill=accent,
            font=self.fit_font(f"DX7 Algorithm {alg_num}", mid_x - x0 - 12, 12, bold=True),
        )
        bw = (mid_x - x0 - 24) / 3.0
        bh = max(32.0, (y1 - y0 - 52) / 2.0)
        for i in range(6):
            op = i + 1
            col = i % 3
            row = i // 3
            bx0 = x0 + 8 + col * (bw + 4)
            by0 = y0 + 34 + row * (bh + 6)
            is_car = op in carriers
            z_lvl = self._get_zctrl(f"op{op}_operator_output_level")
            lvl_txt = format_zctrl_value(z_lvl) if z_lvl else "--"
            self.draw_pill(
                bx0,
                by0,
                bx0 + bw,
                by0 + bh,
                f"OP{op} {'C' if is_car else 'M'}\n{lvl_txt}",
                is_car,
                accent,
                "subpage",
                f"Osc: OP{op}",
            )

        rx0 = mid_x + gap
        fw = (x1 - rx0 - gap * 5) / 6.0
        active_ctrls = self.get_active_zctrls()
        for i in range(6):
            op = i + 1
            fx0 = rx0 + i * (fw + gap)
            z_lvl = self._get_zctrl(f"op{op}_operator_output_level")
            enc_idx = active_ctrls.index(z_lvl) if z_lvl in active_ctrls else None
            self.draw_vfader(
                fx0,
                y0,
                fx0 + fw,
                y1,
                z_lvl,
                label=f"OP{op}",
                accent=accent if op in carriers else "#868e96",
                enc_idx=enc_idx,
            )

    def _draw_env_body(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 6
        sub_h = 34
        oi = self.op_idx + 1
        cur_is_levels = self.active_page_title.endswith(" L")

        op_w = (x1 - x0 - gap * 7 - 120) / 6.0
        for i in range(6):
            bx0 = x0 + i * (op_w + gap)
            suffix = "L" if cur_is_levels else "R"
            self.draw_pill(
                bx0,
                y0,
                bx0 + op_w,
                y0 + sub_h,
                f"OP{i + 1}",
                i == self.op_idx,
                accent,
                "subpage",
                f"Env: OP{i + 1} {suffix}",
            )
        rx0 = x1 - 120
        self.draw_pill(
            rx0, y0, rx0 + 57, y0 + sub_h, "Rates", not cur_is_levels, accent,
            "subpage", f"Env: OP{oi} R",
        )
        self.draw_pill(
            rx0 + 63, y0, x1, y0 + sub_h, "Levels", cur_is_levels, accent,
            "subpage", f"Env: OP{oi} L",
        )

        gy0 = y0 + sub_h + gap
        gy1 = gy0 + max(70.0, (y1 - gy0) * 0.42)
        c.create_rectangle(
            x0, gy0, x1, gy1, fill=self.pal["track"], outline=self.pal["border"], width=1
        )
        rates = [zctrl_norm(self._get_zctrl(f"op{oi}_eg_rate_{k}")) for k in (1, 2, 3, 4)]
        levels = [zctrl_norm(self._get_zctrl(f"op{oi}_eg_level_{k}")) for k in (1, 2, 3, 4)]
        spans = [max(0.08, 1.08 - r) for r in rates]
        tot = sum(spans)
        pts = [x0 + 10, gy1 - 10 - levels[3] * (gy1 - gy0 - 20)]
        cur_x = x0 + 10
        inner_w = max(20.0, x1 - x0 - 20)
        for sp, lv in zip(spans, levels):
            cur_x += inner_w * (sp / tot)
            pts.extend([cur_x, gy1 - 10 - lv * (gy1 - gy0 - 20)])
        c.create_line(*pts, fill=accent, width=3)

        self.draw_fallback_page(
            x0, gy1 + gap, x1, y1, page_title=self.active_page_title
        )

    def _draw_filter_body(self, x0, y0, x1, y1, accent):
        gap = 8
        mid_x = x0 + (x1 - x0) * 0.52
        z_cut = self._get_zctrl("cutoff")
        z_res = self._get_zctrl("resonance")
        self.draw_xy_pad(
            x0, y0, mid_x, y1, z_cut, z_res,
            label_x="Cutoff", label_y="Resonance", accent=accent,
        )
        rx0 = mid_x + gap
        rh = (y1 - y0 - gap) / 2.0
        self.draw_slider(
            rx0, y0, x1, y0 + rh, self._get_zctrl("output"),
            label="Master Out", accent=accent, enc_idx=2,
        )
        self.draw_slider(
            rx0, y0 + rh + gap, x1, y1, self._get_zctrl("feedback"),
            label="Feedback", accent=accent, enc_idx=3,
        )
