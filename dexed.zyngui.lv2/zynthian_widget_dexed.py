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
- Authentic 32-algorithm DX7 FM topology diagram (carriers, modulators, feedback loop)
- Universal visual controls from ZynthianTouchWidget (LFO wave icons, bipolar Transpose,
  interactive SVF Filter response curve, DX7 4-stage Rate/Level envelope graph)
- Zynthianic navigation (Short/Bold UP/DOWN, ALT+LEFT/RIGHT, Short SELECT + encoder 4)
- Deduplicated remaining Dexed parameters in compact 4-control More fallback pages
- Clean ctrl_screens_dict restoration when Custom GUI Widget is disabled
"""

import re
import tkinter

from zyngui.zynthian_widget_touch import (
    TouchSection,
    TouchSubpage,
    ZynthianTouchWidget,
    format_zctrl_value,
    mix_hex,
    set_zctrl_norm,
    zctrl_norm,
)

MULTI_INSTANCE = True

# Signature Yamaha DX7 / Dexed Hardware Palette Accents
DX7_TEAL = "#2ecc9a"       # Iconic DX7 emerald-teal (carriers, primary accent)
DX7_MOD = "#5aa8f5"        # Cool steel-blue (modulators in FM topology)
DX7_AMBER = "#e8a838"      # Warm DX7 gold/amber (feedback loop, highlights)

# 32 Authentic Yamaha DX7 Algorithms:
# alg_num (1..32): (carriers_tuple, [(src, dst), ...], feedback_op)
DX7_ALGOS = {
    1:  ((1, 3),             [(6, 5), (5, 4), (4, 3), (2, 1)],                 6),
    2:  ((1, 3),             [(6, 5), (5, 4), (4, 3), (2, 1)],                 2),
    3:  ((1, 4),             [(6, 5), (5, 4), (3, 2), (2, 1)],                 6),
    4:  ((1, 4),             [(6, 5), (5, 4), (3, 2), (2, 1)],                 6),
    5:  ((1, 3, 5),          [(6, 5), (4, 3), (2, 1)],                         6),
    6:  ((1, 3, 5),          [(6, 5), (4, 3), (2, 1)],                         6),
    7:  ((1, 3),             [(6, 5), (5, 3), (4, 3), (2, 1)],                 6),
    8:  ((1, 3),             [(6, 5), (5, 3), (4, 3), (2, 1)],                 4),
    9:  ((1, 3),             [(6, 5), (5, 3), (4, 3), (2, 1)],                 2),
    10: ((1, 4),             [(6, 4), (5, 4), (3, 2), (2, 1)],                 3),
    11: ((1, 4),             [(6, 4), (5, 4), (3, 2), (2, 1)],                 6),
    12: ((1, 3),             [(6, 3), (5, 3), (4, 3), (2, 1)],                 2),
    13: ((1, 3),             [(6, 3), (5, 3), (4, 3), (2, 1)],                 6),
    14: ((1, 3),             [(6, 4), (5, 4), (4, 3), (2, 1)],                 6),
    15: ((1, 3),             [(6, 4), (5, 4), (4, 3), (2, 1)],                 2),
    16: ((1,),               [(6, 5), (5, 1), (4, 3), (3, 1), (2, 1)],         6),
    17: ((1,),               [(6, 5), (5, 1), (4, 3), (3, 1), (2, 1)],         2),
    18: ((1,),               [(6, 5), (5, 4), (4, 1), (3, 1), (2, 1)],         3),
    19: ((1, 4, 5),          [(6, 5), (6, 4), (3, 2), (2, 1)],                 6),
    20: ((1, 2, 4),          [(6, 4), (5, 4), (3, 2), (3, 1)],                 3),
    21: ((1, 2, 4, 5),       [(6, 5), (6, 4), (3, 2), (3, 1)],                 3),
    22: ((1, 3, 4, 5),       [(6, 5), (6, 4), (6, 3), (2, 1)],                 6),
    23: ((1, 2, 4, 5),       [(6, 5), (6, 4), (3, 2)],                         6),
    24: ((1, 2, 3, 4, 5),    [(6, 5), (6, 4), (6, 3)],                         6),
    25: ((1, 2, 3, 4, 5),    [(6, 5), (6, 4)],                                 6),
    26: ((1, 2, 4),          [(6, 4), (5, 4), (3, 2)],                         6),
    27: ((1, 2, 4),          [(6, 4), (5, 4), (3, 2)],                         3),
    28: ((1, 3, 6),          [(5, 4), (4, 3), (2, 1)],                         5),
    29: ((1, 2, 3, 5),       [(6, 5), (4, 3)],                                 6),
    30: ((1, 2, 3, 6),       [(5, 4), (4, 3)],                                 5),
    31: ((1, 2, 3, 4, 5),    [(6, 5)],                                         6),
    32: ((1, 2, 3, 4, 5, 6), [],                                               6),
}

LFO_WAVE_KINDS = ("tri", "saw_down", "saw_up", "square", "sine", "sh")


def _norm_key(text):
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


def _fmt_svf_hz(zctrl):
    hz = 20.0 * (1000.0 ** zctrl_norm(zctrl))
    if hz >= 1000.0:
        return f"{hz / 1000.0:.2f}k" if hz < 10000.0 else f"{hz / 1000.0:.1f}k"
    return f"{int(round(hz))}Hz"


def _fmt_transpose(zctrl):
    st = int(round(zctrl_norm(zctrl) * 48)) - 24
    return f"{st:+d} st" if st != 0 else "0 st"


def _compute_algo_layout(alg_num):
    """Compute clean (nx, row) positions for OP 1..6 in the given DX7 algorithm."""
    carriers, mods, _ = DX7_ALGOS.get(alg_num, DX7_ALGOS[1])
    depth = {op: 0 for op in carriers}
    for _ in range(6):
        for src, dst in mods:
            if dst in depth:
                depth[src] = max(depth.get(src, 0), depth[dst] + 1)
    for op in range(1, 7):
        depth.setdefault(op, 0)

    rows = {}
    for op in range(1, 7):
        rows.setdefault(depth[op], []).append(op)
    max_row = max(rows.keys()) if rows else 0

    pos = {}
    c_sorted = sorted(carriers)
    n_c = max(1, len(c_sorted))
    for i, op in enumerate(c_sorted):
        pos[op] = ((i + 0.5) / n_c, 0)

    for r in range(1, max_row + 1):
        ops_r = sorted(rows.get(r, []))
        desired = []
        for op in ops_r:
            tgts = [dst for src, dst in mods if src == op and dst in pos]
            cx = sum(pos[t][0] for t in tgts) / len(tgts) if tgts else 0.5
            desired.append((cx, op))
        desired.sort()
        min_dx = 1.0 / max(len(ops_r) + 0.4, 3.2)
        xs = [d[0] for d in desired]
        for k in range(1, len(xs)):
            if xs[k] - xs[k - 1] < min_dx:
                xs[k] = xs[k - 1] + min_dx
        if xs:
            if xs[-1] > 0.90:
                shift = xs[-1] - 0.90
                xs = [max(0.10, x - shift) for x in xs]
            if xs[0] < 0.10:
                shift = 0.10 - xs[0]
                xs = [min(0.90, x + shift) for x in xs]
        for x_val, (_, op) in zip(xs, desired):
            pos[op] = (x_val, r)

    return pos, max_row


class zynthian_widget_dexed(ZynthianTouchWidget):
    """Dexed FM Synth widget built on ZynthianTouchWidget."""

    def _enc_color(self, accent=None):
        return DX7_TEAL

    def __init__(self, parent):
        super().__init__(parent)
        self._ctrl_by_sym = {}
        self._ctrl_by_norm = {}
        self.op_idx = 0
        self.eco_on = False
        self._eco_backup = {}
        self._apply_dexed_palette()

    def _apply_dexed_palette(self):
        """Authentic Yamaha DX7 / Dexed dark graphite + emerald-teal LCD hardware palette."""
        self.pal = {
            "bg": "#15181c",
            "panel": "#21262d",
            "panel_hi": "#2c333c",
            "bevel": "#3b4452",
            "lcd": "#0e1715",
            "border": "#37404c",
            "border_hi": "#556275",
            "cap": "#39424f",
            "cap_hi": "#93a3b8",
            "grid": "#1a2825",
            "track": "#12161b",
            "accent": DX7_TEAL,
            "signal": DX7_TEAL,
            "mod": DX7_MOD,
            "amber": DX7_AMBER,
            "text": "#f0f4f8",
            "text_sub": "#bac4d0",
            "dim": "#7c8899",
            "warn": DX7_AMBER,
            "error": "#e86464",
        }
        try:
            self.widget_canvas.configure(bg=self.pal["bg"])
        except Exception:
            pass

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

        osc_subs = []
        for oi in range(1, 7):
            osc_subs.append(
                TouchSubpage(
                    title=f"Osc: OP{oi} Tune",
                    label=f"OP{oi} Tune",
                    controls=self._resolve_items([
                        (f"op{oi}_operator_output_level", f"OP{oi} Level"),
                        (f"op{oi}_osc_freq_coarse", f"OP{oi} Coarse"),
                        (f"op{oi}_osc_freq_fine", f"OP{oi} Fine"),
                        (f"op{oi}_osc_detune", f"OP{oi} Detune"),
                    ]),
                    meta={"section": "Osc", "op": oi - 1, "bank": 0},
                )
            )
            osc_subs.append(
                TouchSubpage(
                    title=f"Osc: OP{oi} Mode",
                    label=f"OP{oi} Mode",
                    controls=self._resolve_items([
                        (f"op{oi}_enable", f"OP{oi} Enable"),
                        (f"op{oi}_osc_mode", f"OP{oi} Mode"),
                        (f"op{oi}_key_vel_sensitivity", f"OP{oi} VelSns"),
                        (f"op{oi}_amp_mod_sensitivity", f"OP{oi} AmpMod"),
                    ]),
                    meta={"section": "Osc", "op": oi - 1, "bank": 1},
                )
            )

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

        scale_subs = []
        for oi in range(1, 7):
            scale_subs.append(
                TouchSubpage(
                    title=f"Scale: OP{oi} Depth",
                    label=f"OP{oi} Depth",
                    controls=self._resolve_items([
                        (f"op{oi}_kbd_lev_scl_brk_pt", f"OP{oi} BreakPt"),
                        (f"op{oi}_kbd_lev_scl_lft_depth", f"OP{oi} L Depth"),
                        (f"op{oi}_kbd_lev_scl_rht_depth", f"OP{oi} R Depth"),
                        (f"op{oi}_kbd_rate_scaling", f"OP{oi} RateScl"),
                    ]),
                    meta={"section": "Scale", "op": oi - 1, "bank": 0},
                )
            )
            scale_subs.append(
                TouchSubpage(
                    title=f"Scale: OP{oi} Curve",
                    label=f"OP{oi} Curve",
                    controls=self._resolve_items([
                        (f"op{oi}_kbd_lev_scl_lft_curve", f"OP{oi} L Curve"),
                        (f"op{oi}_kbd_lev_scl_rht_curve", f"OP{oi} R Curve"),
                        ("oscillator_sync", "Key Sync"),
                        (f"op{oi}_enable", f"OP{oi} Enable"),
                    ]),
                    meta={"section": "Scale", "op": oi - 1, "bank": 1},
                )
            )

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
            TouchSection("Algo", "", algo_subs),
            TouchSection("Osc", "", osc_subs),
            TouchSection("Env", "", env_subs),
            TouchSection("Scale", "", scale_subs),
            TouchSection("LFO", "", lfo_subs),
            TouchSection("Filter", "", flt_subs),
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
    # ECO CPU Tamer & Algorithm Step
    # ------------------------------------------------------------------

    def _alg_num(self):
        z = self._get_zctrl("algorithm_num")
        if z is None:
            return 1
        return max(1, min(32, int(round(1 + zctrl_norm(z) * 31))))

    def _set_algo(self, idx):
        z = self._get_zctrl("algorithm_num")
        if z is None:
            return
        idx = max(0, min(31, int(idx)))
        set_zctrl_norm(z, idx / 31.0)

    def _step_algo(self, delta):
        nxt = (self._alg_num() - 1 + delta) % 32
        self._set_algo(nxt)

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
        if kind == "algo_step":
            self._step_algo(payload)
            return True
        if kind == "algo_pick":
            self.open_picker(
                "DX7 Algorithm",
                [f"Alg {i}" for i in range(1, 33)],
                self._alg_num() - 1,
                self._set_algo,
            )
            return True
        return False

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def state_snapshot(self):
        return (
            super().state_snapshot(),
            self.op_idx,
            self.eco_on,
            self._alg_num(),
            round(zctrl_norm(self._get_zctrl("feedback")), 3),
        )

    def header_height(self):
        h = max(1, int(self.height))
        return max(46, min(56, int(h * 0.135)))

    def _subbar_height(self):
        h = max(1, int(self.height))
        return max(40, min(48, int(h * 0.11)))

    def _draw_dexed_card(self, x0, y0, x1, y1, active=False, accent=None, enc_idx=None):
        """Hardware beveled DX7 panel with subtle top bevel and active-encoder highlight."""
        c = self.widget_canvas
        c.create_rectangle(
            x0, y0, x1, y1,
            fill=self.pal["panel"],
            outline=self._card_outline(active, accent),
            width=1,
        )
        c.create_line(x0 + 1, y0 + 1, x1 - 1, y0 + 1, fill=self.pal["bevel"], width=1)
        if active:
            self._draw_active_bar(x0, y0, y1, True, accent, enc_idx=enc_idx)

    def _draw_dx7_cap(self, cx, cy, cap_w, cap_h, vertical=False):
        """Classic Yamaha DX7 rectangular hardware slider cap with center notch."""
        c = self.widget_canvas
        x0, y0 = cx - cap_w * 0.5, cy - cap_h * 0.5
        x1, y1 = cx + cap_w * 0.5, cy + cap_h * 0.5
        c.create_rectangle(x0, y0, x1, y1, fill=self.pal["cap"], outline=self.pal["cap_hi"], width=1)
        if vertical:
            c.create_line(x0 + 2, cy, x1 - 2, cy, fill=self.pal["text"], width=2)
        else:
            c.create_line(cx, y0 + 2, cx, y1 - 2, fill=self.pal["text"], width=2)

    def draw_slider(
        self,
        x0,
        y0,
        x1,
        y1,
        zctrl,
        label=None,
        accent=None,
        enc_idx=None,
        fmt=None,
    ):
        """DX7 beveled horizontal slider with recessed groove, scale ticks & data-entry cap."""
        c = self.widget_canvas
        accent = accent or self.pal["accent"]
        lbl = label if label is not None else getattr(zctrl, "short_name", None) or getattr(zctrl, "name", "")
        val_txt = format_zctrl_value(zctrl, fmt=fmt)
        norm = zctrl_norm(zctrl)

        self._draw_dexed_card(x0, y0, x1, y1, active=(enc_idx is not None), accent=accent, enc_idx=enc_idx)
        h = max(30.0, y1 - y0)
        compact = h < 66.0
        pad = 10 if compact else 12
        lbl_x0 = self._enc_label_x0(x0, pad, enc_idx)
        if compact:
            text_y = y0 + max(10.0, h * 0.28)
            cy = y0 + h * 0.72
            val_fsz, lbl_fsz = 11, 10
            cap_w, cap_h = 10.0, max(13.0, min(16.0, h * 0.34))
        else:
            block_h = 24.0 + 18.0 + 8.0
            top = y0 + max(8.0, (h - block_h) * 0.5)
            text_y = top + 10.0
            cy = min(y1 - 14.0, top + 36.0)
            val_fsz = 13 if h >= 80 else 12
            lbl_fsz = 11 if h >= 80 else 10
            cap_w, cap_h = 12.0, 18.0

        val_w = max(46.0, min(115.0, (x1 - x0) * 0.42))
        lbl_w = max(24.0, (x1 - pad - val_w - 4.0) - lbl_x0)
        c.create_text(
            lbl_x0, text_y, text=lbl, fill=self.pal["text_sub"], anchor="w",
            font=self.fit_font(lbl, lbl_w, lbl_fsz, bold=True),
        )
        c.create_text(
            x1 - pad, text_y, text=val_txt, fill=self.pal["text"], anchor="e",
            font=self.fit_font(val_txt, val_w, val_fsz, bold=True),
        )

        tx0 = x0 + pad
        tx1 = x1 - pad
        ty0, ty1 = cy - 2.0, cy + 2.0
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            gx = tx0 + (tx1 - tx0) * frac
            c.create_line(gx, ty0 - 4, gx, ty0 - 1, fill=self.pal["border"], width=1)
        c.create_rectangle(tx0, ty0, tx1, ty1, fill=self.pal["track"], outline=self.pal["border"], width=1)
        fx1 = tx0 + (tx1 - tx0) * norm
        if fx1 > tx0 + 2:
            c.create_line(tx0 + 1, cy, fx1, cy, fill=accent, width=2)
        dnorm = self._default_norm(zctrl)
        if dnorm is not None:
            dx = tx0 + (tx1 - tx0) * dnorm
            c.create_line(dx, ty1 + 2, dx, ty1 + 5, fill=self.pal["dim"], width=1)
        thumb_x = max(tx0 + cap_w * 0.5, min(tx1 - cap_w * 0.5, fx1))
        self._draw_dx7_cap(thumb_x, cy, cap_w, cap_h, vertical=False)

        self.add_hitbox(x0, y0, x1, y1, "slider", {"zctrl": zctrl, "x0": tx0, "x1": tx1})

    def draw_bipolar_slider(
        self,
        x0,
        y0,
        x1,
        y1,
        zctrl,
        label=None,
        accent=None,
        enc_idx=None,
        fmt=None,
        center=0.5,
    ):
        """DX7 center-zero bipolar slider with recessed groove & data-entry cap."""
        c = self.widget_canvas
        accent = accent or self.pal["accent"]
        lbl = label if label is not None else getattr(zctrl, "short_name", None) or getattr(zctrl, "name", "")
        val_txt = format_zctrl_value(zctrl, fmt=fmt)
        norm = zctrl_norm(zctrl)

        self._draw_dexed_card(x0, y0, x1, y1, active=(enc_idx is not None), accent=accent, enc_idx=enc_idx)
        h = max(30.0, y1 - y0)
        compact = h < 66.0
        pad = 10 if compact else 12
        lbl_x0 = self._enc_label_x0(x0, pad, enc_idx)
        if compact:
            text_y = y0 + max(10.0, h * 0.28)
            cy = y0 + h * 0.72
            val_fsz, lbl_fsz = 11, 10
            cap_w, cap_h = 10.0, max(13.0, min(16.0, h * 0.34))
        else:
            block_h = 24.0 + 18.0 + 8.0
            top = y0 + max(8.0, (h - block_h) * 0.5)
            text_y = top + 10.0
            cy = min(y1 - 14.0, top + 36.0)
            val_fsz = 13 if h >= 80 else 12
            lbl_fsz = 11 if h >= 80 else 10
            cap_w, cap_h = 12.0, 18.0

        val_w = max(46.0, min(115.0, (x1 - x0) * 0.42))
        lbl_w = max(24.0, (x1 - pad - val_w - 4.0) - lbl_x0)
        c.create_text(
            lbl_x0, text_y, text=lbl, fill=self.pal["text_sub"], anchor="w",
            font=self.fit_font(lbl, lbl_w, lbl_fsz, bold=True),
        )
        c.create_text(
            x1 - pad, text_y, text=val_txt, fill=self.pal["text"], anchor="e",
            font=self.fit_font(val_txt, val_w, val_fsz, bold=True),
        )

        tx0 = x0 + pad
        tx1 = x1 - pad
        ty0, ty1 = cy - 2.0, cy + 2.0
        c.create_rectangle(tx0, ty0, tx1, ty1, fill=self.pal["track"], outline=self.pal["border"], width=1)
        cx = tx0 + (tx1 - tx0) * max(0.0, min(1.0, float(center)))
        vx = tx0 + (tx1 - tx0) * norm
        c.create_line(cx, ty0 - 5, cx, ty1 + 5, fill=self.pal["border_hi"], width=1)
        if abs(vx - cx) > 2:
            c.create_line(min(cx, vx), cy, max(cx, vx), cy, fill=accent, width=2)
        thumb_x = max(tx0 + cap_w * 0.5, min(tx1 - cap_w * 0.5, vx))
        self._draw_dx7_cap(thumb_x, cy, cap_w, cap_h, vertical=False)

        self.add_hitbox(x0, y0, x1, y1, "slider", {"zctrl": zctrl, "x0": tx0, "x1": tx1})

    def draw_vfader(
        self,
        x0,
        y0,
        x1,
        y1,
        zctrl,
        label=None,
        accent=None,
        enc_idx=None,
        fmt=None,
    ):
        """DX7 vertical operator fader with scale ticks and metallic hardware cap."""
        c = self.widget_canvas
        accent = accent or self.pal["accent"]
        lbl = label if label is not None else getattr(zctrl, "short_name", None) or getattr(zctrl, "name", "")
        val_txt = format_zctrl_value(zctrl, fmt=fmt)
        norm = zctrl_norm(zctrl)

        active = enc_idx is not None
        c.create_rectangle(
            x0, y0, x1, y1,
            fill=self.pal["panel"],
            outline=self._card_outline(active, accent),
            width=1,
        )
        c.create_line(x0 + 1, y0 + 1, x1 - 1, y0 + 1, fill=self.pal["bevel"], width=1)
        if active:
            c.create_rectangle(
                x0 + 2, y0 + 1, x1 - 2, y0 + 3,
                fill=mix_hex(self.pal["panel"], self._enc_color(accent), self.ENC_BAR_MIX),
                outline="",
            )

        cx = (x0 + x1) * 0.5
        inner_w = max(16.0, x1 - x0 - 6.0)
        c.create_text(
            cx, y0 + 14, text=lbl,
            fill=accent if active else self.pal["text_sub"],
            font=self.fit_font(lbl, inner_w, 10, bold=True),
        )
        ty0 = y0 + 28
        ty1 = y1 - 28
        slot_w = 4.0
        tx0 = cx - slot_w * 0.5
        tx1 = cx + slot_w * 0.5
        for k in range(0, 9):
            gy = ty1 - (ty1 - ty0) * (k / 8.0)
            tlen = 4 if k in (0, 4, 8) else 2
            tcol = self.pal["border_hi"] if k in (0, 4, 8) else self.pal["border"]
            c.create_line(tx0 - tlen - 3, gy, tx0 - 3, gy, fill=tcol, width=1)
            c.create_line(tx1 + 3, gy, tx1 + tlen + 3, gy, fill=tcol, width=1)
        c.create_rectangle(tx0, ty0, tx1, ty1, fill=self.pal["track"], outline=self.pal["border"], width=1)
        fy0 = ty1 - (ty1 - ty0) * norm
        if ty1 > fy0 + 2:
            c.create_line(cx, fy0, cx, ty1 - 1, fill=accent, width=2)
        cap_w = max(14.0, min(22.0, (x1 - x0) * 0.56))
        cap_y = max(ty0 + 6, min(ty1 - 6, fy0))
        self._draw_dx7_cap(cx, cap_y, cap_w, 11.0, vertical=True)
        c.create_text(
            cx, y1 - 13, text=val_txt,
            fill=self.pal["text"] if active else self.pal["text_sub"],
            font=self.fit_font(val_txt, inner_w, 10, bold=active),
        )
        self.add_hitbox(x0, y0, x1, y1, "vfader", {"zctrl": zctrl, "y0": ty0, "y1": ty1})

    def draw_toggle(self, x0, y0, x1, y1, zctrl, label=None, accent=None, enc_idx=None):
        """DX7 hardware LED toggle card without dark OFF fill."""
        c = self.widget_canvas
        accent = accent or self.pal["accent"]
        lbl = label if label is not None else getattr(zctrl, "short_name", None) or getattr(zctrl, "name", "")
        is_on = zctrl_norm(zctrl) >= 0.5
        val_txt = (format_zctrl_value(zctrl) or ("ON" if is_on else "OFF")).upper()
        self._draw_dexed_card(x0, y0, x1, y1, active=(enc_idx is not None), accent=accent, enc_idx=enc_idx)

        pad = 12
        lbl_x0 = self._enc_label_x0(x0, pad, enc_idx)
        cy = (y0 + y1) * 0.5
        pill_w = min(74.0, (x1 - x0) * 0.34)
        pill_h = min(32.0, (y1 - y0) * 0.54)
        px0 = x1 - pad - pill_w
        px1 = x1 - pad
        py0 = cy - pill_h * 0.5
        py1 = cy + pill_h * 0.5
        c.create_rectangle(
            px0, py0, px1, py1,
            fill=mix_hex(accent, self.pal["panel"], 0.74) if is_on else self.pal["panel"],
            outline=accent if is_on else self.pal["border"],
            width=1,
        )
        if is_on:
            c.create_rectangle(px0 + 3, py1 - 3, px1 - 3, py1, fill=accent, outline="")
        c.create_text(
            (px0 + px1) * 0.5, cy,
            text=val_txt,
            fill=self.pal["text"] if is_on else self.pal["dim"],
            font=self.fit_font(val_txt, pill_w - 8, 11, bold=True),
        )
        c.create_text(
            lbl_x0, cy, text=lbl,
            fill=self.pal["text"] if is_on else self.pal["text_sub"],
            anchor="w",
            font=self.fit_font(lbl, max(24, px0 - (lbl_x0 + 6)), 11, bold=True),
        )
        self.add_hitbox(x0, y0, x1, y1, "toggle", {"zctrl": zctrl})

    def _draw_eco_toggle(self, x0, y0, x1, y1):
        """Hardware LED ECO toggle button in the top-right header."""
        c = self.widget_canvas
        fill = self.pal["panel_hi"] if self.eco_on else self.pal["panel"]
        outline = DX7_TEAL if self.eco_on else self.pal["border"]
        c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=1)
        c.create_line(x0 + 1, y0 + 1, x1 - 1, y0 + 1, fill=self.pal["bevel"], width=1)
        if self.eco_on:
            c.create_rectangle(x0 + 3, y1 - 3, x1 - 3, y1, fill=DX7_TEAL, outline="")
        cy = (y0 + y1) * 0.5
        cx = (x0 + x1) * 0.5
        led_r = 3.2
        led_x = x0 + 11.0
        c.create_oval(
            led_x - led_r, cy - led_r, led_x + led_r, cy + led_r,
            fill=DX7_TEAL if self.eco_on else "",
            outline=DX7_TEAL if self.eco_on else self.pal["dim"],
            width=1.2,
        )
        c.create_text(
            cx + 5.0, cy, text="ECO",
            fill=self.pal["text"] if self.eco_on else self.pal["dim"],
            font=self.fit_font("ECO", max(20, x1 - x0 - 18), 11, bold=self.eco_on),
        )
        self.add_hitbox(x0, y0, x1, y1, "eco", None)

    def draw_frame(self):
        w, h = self.width, self.height
        if w < 80 or h < 60:
            return
        pad = 6
        gap = 6
        hdr_h = self.header_height()
        eco_w = 58
        self.draw_header_tabs(
            pad,
            pad,
            w - pad - eco_w - gap,
            pad + hdr_h,
            gap=gap,
        )
        self._draw_eco_toggle(w - pad - eco_w, pad, w - pad, pad + hdr_h)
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
        sub_h = self._subbar_height()

        if sec.title == "Algo":
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self._draw_algo_body(x0, y0 + sub_h + gap, x1, y1, accent)
        elif sec.title == "Osc":
            oi = self.op_idx + 1
            self._draw_op_bar(x0, y0, x1, y0 + sub_h, accent, "Osc", "Tune")
            subs = [self._subpage_by_title(sec, f"Osc: OP{oi} Tune"), self._subpage_by_title(sec, f"Osc: OP{oi} Mode")]
            self.draw_multi_quad_grid(x0, y0 + sub_h + gap, x1, y1, subs, accent=accent, cols=2)
        elif sec.title == "Scale":
            oi = self.op_idx + 1
            self._draw_op_bar(x0, y0, x1, y0 + sub_h, accent, "Scale", "Depth")
            subs = [self._subpage_by_title(sec, f"Scale: OP{oi} Depth"), self._subpage_by_title(sec, f"Scale: OP{oi} Curve")]
            self.draw_multi_quad_grid(x0, y0 + sub_h + gap, x1, y1, subs, accent=accent, cols=2)
        elif sec.title == "Filter" and self.active_subpage_idx == 0:
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self._draw_filter_body(x0, y0 + sub_h + gap, x1, y1, accent)
        elif sec.title == "LFO" and self.active_subpage_idx == 1:
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self._draw_lfo_mode_body(x0, y0 + sub_h + gap, x1, y1, accent)
        elif sec.title == "Env":
            self._draw_env_body(x0, y0, x1, y1, accent, sec)
        else:
            self.draw_subpage_bar(x0, y0, x1, y0 + sub_h, gap=gap)
            self.draw_control_grid(x0, y0 + sub_h + gap, x1, y1, accent=accent)

    def _subpage_by_title(self, sec, title):
        for s in sec.subpages:
            if s.title == title:
                return s
        return None

    def _draw_op_bar(self, x0, y0, x1, y1, accent, prefix, default_mode):
        """Full-width OP1..OP6 segmented bar (all 8 params of the chosen operator show below)."""
        c = self.widget_canvas
        gap = 4
        fsz = max(11, min(14, int((y1 - y0) * 0.32)))
        c.create_rectangle(x0, y0, x1, y1, fill=self.pal["track"], outline=self.pal["border"], width=1)
        op_w = (x1 - x0 - 4 - gap * 5) / 6.0
        for i in range(6):
            bx0 = x0 + 2 + i * (op_w + gap)
            bx1 = bx0 + op_w
            sel = i == self.op_idx
            if sel:
                c.create_rectangle(bx0, y0 + 2, bx1, y1 - 2, fill=self.pal["panel_hi"], outline=self.pal["border_hi"], width=1)
                c.create_rectangle(bx0 + 3, y1 - 4, bx1 - 3, y1 - 2, fill=accent, outline="")
            c.create_text(
                (bx0 + bx1) * 0.5, (y0 + y1) * 0.5, text=f"OP{i + 1}",
                fill=self.pal["text"] if sel else self.pal["dim"],
                font=self.fit_font(f"OP{i + 1}", op_w - 4, fsz, bold=sel),
            )
            self.add_hitbox(bx0, y0, bx1, y1, "subpage", f"{prefix}: OP{i + 1} {default_mode}")

    def _draw_algo_body(self, x0, y0, x1, y1, accent):
        c = self.widget_canvas
        gap = 8
        mid_x = x0 + (x1 - x0) * 0.48
        alg = self._alg_num()
        carriers, _, _ = DX7_ALGOS.get(alg, DX7_ALGOS[1])

        # Left panel: Algorithm stepper header + Authentic 32-Algorithm FM Diagram
        nav_h = 38
        btn_w = 42
        main_act = self.active_page_title == "Algo: Main"
        self.draw_pill(x0, y0, x0 + btn_w, y0 + nav_h, "◀", False, accent, "algo_step", -1)
        self.draw_pill(mid_x - btn_w, y0, mid_x, y0 + nav_h, "▶", False, accent, "algo_step", 1)
        self.draw_rounded_rect(
            x0 + btn_w + 4, y0, mid_x - btn_w - 4, y0 + nav_h,
            radius=9.0, fill=self.pal["panel"],
            outline=self._card_outline(main_act, accent), width=1,
        )
        alg_txt = f"Algorithm {alg} / 32 ▾"
        c.create_text(
            (x0 + mid_x) * 0.5,
            y0 + nav_h * 0.5,
            text=alg_txt,
            fill=accent,
            font=self.fit_font(alg_txt, mid_x - x0 - 2 * btn_w - 16, 12, bold=True),
        )
        self.add_hitbox(x0 + btn_w + 4, y0, mid_x - btn_w - 4, y0 + nav_h, "algo_pick", None)

        dy0 = y0 + nav_h + 6
        c.create_rectangle(
            x0, dy0, mid_x, y1, fill=self.pal["lcd"], outline=self.pal["border"], width=1
        )
        self._draw_algo_diagram(x0, dy0, mid_x, y1, alg)

        # Right: 6 vertical operator level faders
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
                accent=self.pal["signal"] if op in carriers else self.pal["mod"],
                enc_idx=enc_idx,
            )

    def _draw_algo_diagram(self, x0, y0, x1, y1, alg):
        """Authentic Yamaha DX7 FM topology diagram inside emerald-tinted LCD display."""
        c = self.widget_canvas
        carriers, mods, fb_op = DX7_ALGOS.get(alg, DX7_ALGOS[1])
        pos, max_row = _compute_algo_layout(alg)

        # Subtle DX7 LCD background grid
        for i in range(1, 4):
            gy = y0 + (y1 - y0) * i / 4.0
            c.create_line(x0 + 1, gy, x1 - 1, gy, fill=self.pal["grid"], width=1)

        pad_x, pad_y = 16, 20
        gw = max(20.0, (x1 - x0) - 2 * pad_x)
        gh = max(20.0, (y1 - y0) - 2 * pad_y - 14)
        bw = min(46.0, max(28.0, gw / 5.6))
        bh = min(36.0, max(26.0, gh / max(max_row + 1.4, 2.5)))

        coords = {}
        for op, (nx, row) in pos.items():
            cx = x0 + pad_x + nx * gw
            if max_row == 0:
                cy = (y0 + y1) * 0.5
            else:
                cy = (y1 - pad_y - 8 - bh * 0.5) - (row / max_row) * max(10.0, gh - bh)
            coords[op] = (cx, cy)

        # Output bus line + color-coded legend
        col_car = self.pal["signal"]
        col_mod = self.pal["mod"]
        bus_y = y1 - 10
        c.create_line(x0 + 10, bus_y, x1 - 10, bus_y, fill=col_car, width=2)
        c.create_text(
            x0 + 10, y0 + 10, text="● Carrier", anchor="w",
            fill=col_car, font=self.fit_font("● Carrier", 76, 9, bold=True),
        )
        c.create_text(
            x0 + 82, y0 + 10, text="● Mod", anchor="w",
            fill=col_mod, font=self.fit_font("● Mod", 56, 9, bold=True),
        )
        c.create_text(
            x1 - 10, y0 + 10, text="FB", anchor="e",
            fill=self.pal["amber"], font=self.fit_font("FB", 30, 9, bold=True),
        )

        op_on = {}
        op_lvl = {}
        for op in range(1, 7):
            ze = self._get_zctrl(f"op{op}_enable")
            op_on[op] = True if ze is None else (zctrl_norm(ze) >= 0.5)
            zl = self._get_zctrl(f"op{op}_operator_output_level")
            op_lvl[op] = int(round(zctrl_norm(zl) * 99)) if zl is not None else 99

        # Carrier -> Output bus stems
        for op in carriers:
            cx, cy = coords[op]
            active_c = op_on[op] and op_lvl[op] > 0
            c.create_line(
                cx, cy + bh * 0.5, cx, bus_y,
                fill=col_car if active_c else self.pal["border"],
                width=2.2 if active_c else 1.1,
            )

        # Modulator -> Target arrows
        for src, dst in mods:
            sx, sy = coords[src]
            dx, dy = coords[dst]
            active_m = op_on[src] and op_lvl[src] > 0 and op_on[dst]
            c.create_line(
                sx, sy + bh * 0.5, dx, dy - bh * 0.5,
                fill=col_mod if active_m else self.pal["border"],
                width=2.0 if active_m else 1.1,
                arrow=tkinter.LAST,
            )

        # Feedback loop on fb_op
        if fb_op in coords:
            fx, fy = coords[fb_op]
            z_fb = self._get_zctrl("feedback")
            fb_active = (z_fb is not None and zctrl_norm(z_fb) > 0.01) and op_on[fb_op] and op_lvl[fb_op] > 0
            fb_col = self.pal["amber"] if fb_active else self.pal["dim"]
            c.create_line(
                fx + bw * 0.5, fy,
                fx + bw * 0.5 + 9, fy,
                fx + bw * 0.5 + 9, fy - bh * 0.5 - 7,
                fx, fy - bh * 0.5 - 7,
                fx, fy - bh * 0.5,
                fill=fb_col, width=2.0 if fb_active else 1.1, arrow=tkinter.LAST,
            )

        # Operator boxes with mini level bar (tap jumps to Osc: OPx Tune)
        for op in range(1, 7):
            cx, cy = coords[op]
            bx0, by0, bx1, by1 = cx - bw * 0.5, cy - bh * 0.5, cx + bw * 0.5, cy + bh * 0.5
            is_c = op in carriers
            is_on = op_on[op]
            sel = (op - 1 == self.op_idx)
            lvl = op_lvl[op]
            base_col = col_car if is_c else col_mod
            fill = self.pal["panel_hi"] if sel else (mix_hex(base_col, self.pal["lcd"], 0.84) if (is_on and lvl > 0) else self.pal["bg"])
            outline = base_col if (sel or is_on) else self.pal["border"]
            c.create_rectangle(bx0, by0, bx1, by1, fill=fill, outline=outline, width=2 if sel else 1)
            if is_on and lvl > 0:
                bar_w = (bx1 - bx0 - 4) * (lvl / 99.0)
                c.create_rectangle(bx0 + 2, by1 - 3, bx0 + 2 + bar_w, by1 - 1, fill=base_col, outline="")
            fg = self.pal["text"] if is_on else self.pal["dim"]
            role = "C" if is_c else "M"
            c.create_text(cx, cy - bh * 0.20, text=f"{op}{role}", fill=fg, font=self.fit_font(f"{op}{role}", bw - 4, 9, bold=True))
            c.create_text(
                cx, cy + bh * 0.16,
                text=f"{lvl}" if is_on else "OFF",
                fill=base_col if is_on else self.pal["dim"],
                font=self.fit_font(f"{lvl}", bw - 4, 8, bold=True),
            )
            self.add_hitbox(bx0, by0, bx1, by1, "subpage", f"Osc: OP{op} Tune")

    def _draw_lfo_mode_body(self, x0, y0, x1, y1, accent):
        """Visual LFO waveform icons + LFO Sync + Pitch Sens + Bipolar Transpose."""
        gap = 8
        top_h = max(84.0, (y1 - y0) * 0.44)
        self.draw_wave_selector(
            x0, y0, x1, y0 + top_h,
            self._get_zctrl("lfo_waveform"),
            label="LFO Waveform",
            accent=accent,
            enc_idx=0,
            wave_kinds=LFO_WAVE_KINDS,
        )
        by0 = y0 + top_h + gap
        bw = (x1 - x0 - gap) / 2.0
        bh = (y1 - by0 - gap) / 2.0
        self.draw_toggle(
            x0, by0, x0 + bw, by0 + bh,
            self._get_zctrl("lfo_sync"),
            label="LFO Key Sync",
            accent=accent,
            enc_idx=1,
        )
        self.draw_slider(
            x0 + bw + gap, by0, x1, by0 + bh,
            self._get_zctrl("pitch_mod_sensitivity"),
            label="Pitch Mod Sens",
            accent=accent,
            enc_idx=2,
        )
        self.draw_bipolar_slider(
            x0, by0 + bh + gap, x1, y1,
            self._get_zctrl("transpose"),
            label="Transpose",
            accent=accent,
            enc_idx=3,
            fmt=_fmt_transpose,
            center=0.5,
        )

    def _draw_env_body(self, x0, y0, x1, y1, accent, sec):
        c = self.widget_canvas
        gap = 5
        sub_h = self._subbar_height()
        oi = self.op_idx + 1
        self._draw_op_bar(x0, y0, x1, y0 + sub_h, accent, "Env", "R")

        gy0 = y0 + sub_h + gap
        gy1 = gy0 + max(64.0, (y1 - gy0) * 0.30)
        c.create_rectangle(
            x0, gy0, x1, gy1, fill=self.pal["lcd"], outline=self.pal["border"], width=1
        )
        for i in range(1, 4):
            gy = gy0 + (gy1 - gy0) * i / 4.0
            c.create_line(x0 + 1, gy, x1 - 1, gy, fill=self.pal["grid"], width=1)
        rates = [zctrl_norm(self._get_zctrl(f"op{oi}_eg_rate_{k}")) for k in (1, 2, 3, 4)]
        levels = [zctrl_norm(self._get_zctrl(f"op{oi}_eg_level_{k}")) for k in (1, 2, 3, 4)]
        spans = [max(0.08, 1.08 - r) for r in rates]
        tot = sum(spans)
        pad_x, pad_y = 14.0, 14.0
        base_y = gy1 - pad_y
        inner_h = max(16.0, (gy1 - gy0) - 2 * pad_y)
        inner_w = max(20.0, (x1 - x0) - 2 * pad_x)
        pts = [x0 + pad_x, base_y - levels[3] * inner_h]
        cur_x = x0 + pad_x
        nodes = []
        for sp, lv in zip(spans, levels):
            cur_x += inner_w * (sp / tot)
            ny = base_y - lv * inner_h
            pts.extend([cur_x, ny])
            nodes.append((cur_x, ny))
        poly = [x0 + pad_x, base_y] + pts + [cur_x, base_y]
        c.create_polygon(*poly, fill=mix_hex(accent, self.pal["lcd"], 0.80), outline="")
        c.create_line(*pts, fill=accent, width=2.5)
        for idx, (nx, ny) in enumerate(nodes):
            c.create_oval(nx - 4, ny - 4, nx + 4, ny + 4, fill=accent, outline=self.pal["text"], width=1)
            ly = ny + 12 if ny < gy0 + 18 else ny - 11
            c.create_text(
                nx, ly, text=f"L{idx + 1}",
                fill=self.pal["text_sub"],
                font=self.fit_font(f"L{idx + 1}", 22, 8, bold=True),
            )

        subs = [self._subpage_by_title(sec, f"Env: OP{oi} R"), self._subpage_by_title(sec, f"Env: OP{oi} L")]
        self.draw_multi_quad_grid(x0, gy1 + gap, x1, y1, subs, accent=accent, cols=2)

    def _draw_filter_body(self, x0, y0, x1, y1, accent):
        gap = 8
        mid_x = x0 + (x1 - x0) * 0.56
        z_cut = self._get_zctrl("cutoff")
        z_res = self._get_zctrl("resonance")
        self.draw_filter_curve(
            x0, y0, mid_x, y1, z_cut, z_res,
            mode="lp",
            label_cut="Cutoff",
            label_res="Res",
            accent=accent,
            fmt_cut=_fmt_svf_hz,
            active_enc=True,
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
