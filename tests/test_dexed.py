"""Headless tests for dexed.zyngui.lv2 using zynthian-ui's zynthian_widget_touch."""

import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dexed.zyngui.lv2"
ZYNTHIAN_UI_DIR = Path(
    os.environ.get("ZYNTHIAN_UI_DIR", str(ROOT.parent / "zynthian-ui"))
)


def _load_modules():
    # Reuse the fake Tk / host setup from zynthian-ui/tests/test_widget_touch.py
    spec_t = importlib.util.spec_from_file_location(
        "zynthian_ui_test_touch", ZYNTHIAN_UI_DIR / "tests" / "test_widget_touch.py"
    )
    tmod = importlib.util.module_from_spec(spec_t)
    spec_t.loader.exec_module(tmod)
    tmod._install_fake_tk_and_base()

    spec_d = importlib.util.spec_from_file_location(
        "zynthian_widget_dexed", BUNDLE / "zynthian_widget_dexed.py"
    )
    dmod = importlib.util.module_from_spec(spec_d)
    sys.modules["zynthian_widget_dexed"] = dmod
    spec_d.loader.exec_module(dmod)
    return tmod, dmod


def _make_dexed_processor(tmod):
    cdict = {}

    def add(sym, **kw):
        cdict[sym] = tmod.FakeZCtrl(sym, **kw)

    add("algorithm_num", value=0.0, vmin=0.0, vmax=1.0, default=0.0)
    add("feedback", value=0.2, default=0.0)
    add("transpose", value=24, vmin=0, vmax=48, default=24, is_integer=True)
    add("master_tune", value=0.5, default=0.5)
    add("cutoff", value=0.8, default=1.0)
    add("resonance", value=0.1, default=0.0)
    add("output", value=0.8, default=0.8)
    add("engine", value=0, vmin=0, vmax=2, default=0, labels=["Modern", "Mark I", "OPL"], ticks=[0, 1, 2])
    add("number_of_voices", value=16, vmin=1, vmax=16, default=16, is_integer=True)
    add("pitch_bend_range", value=2, vmin=0, vmax=12, default=2, is_integer=True)
    add("lfo_speed", value=0.3)
    add("lfo_delay", value=0.0)
    add("lfo_pitch_mod_depth", value=0.0)
    add("lfo_amp_mod_depth", value=0.0)
    add("lfo_waveform", value=0, labels=["Tri", "SawD", "SawU", "Sqr", "Sin", "S&H"], ticks=[0, 1, 2, 3, 4, 5])
    add("lfo_sync", value=0, is_toggle=True, labels=["Off", "On"], ticks=[0, 1])
    add("pitch_mod_sensitivity", value=0.2)
    for k in (1, 2, 3, 4):
        add(f"pitch_eg_rate_{k}", value=0.9)
        add(f"pitch_eg_level_{k}", value=0.5)
    for oi in range(1, 7):
        add(f"op{oi}_operator_output_level", value=0.8)
        add(f"op{oi}_osc_freq_coarse", value=0.1)
        add(f"op{oi}_osc_freq_fine", value=0.0)
        add(f"op{oi}_osc_detune", value=0.5)
        add(f"op{oi}_kbd_lev_scl_brk_pt", value=0.5)
        add(f"op{oi}_kbd_lev_scl_lft_depth", value=0.0)
        add(f"op{oi}_kbd_lev_scl_rht_depth", value=0.0)
        add(f"op{oi}_kbd_rate_scaling", value=0.0)
        for k in (1, 2, 3, 4):
            add(f"op{oi}_eg_rate_{k}", value=0.7)
            add(f"op{oi}_eg_level_{k}", value=0.8 if k < 4 else 0.0)

    add("mono_mode", value=0, is_toggle=True, labels=["Off", "On"], ticks=[0, 1])
    add("portamento_mode", value=0, labels=["Retain", "Follow", "Gliss"], ticks=[0, 1, 2])
    add("portamento_time", value=0.25, default=0.0)
    add("op1_enable", value=1, is_toggle=True, labels=["Off", "On"], ticks=[0, 1])

    raw_screens = {}
    all_ctrls = list(cdict.values())
    for i in range(0, len(all_ctrls), 4):
        raw_screens[f"Raw {i // 4 + 1}"] = all_ctrls[i : i + 4]
    return tmod.FakeProcessor(cdict, raw_screens)


class DexedWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmod, cls.dmod = _load_modules()

    def _make(self):
        proc = _make_dexed_processor(self.tmod)
        ctrl = self.tmod.FakeControlView(proc)
        w = self.dmod.zynthian_widget_dexed(ctrl)
        w.width, w.height = 640, 400
        w.set_processor(proc)
        w.show()
        w.redraw()
        return proc, ctrl, w

    def test_sections_navigation_and_fallback(self):
        proc, ctrl, w = self._make()
        self.assertEqual([s.title for s in w._sections], ["Algo", "Osc", "Env", "Scale", "LFO", "Filter", "More"])
        self.assertTrue(w._sections[-1].is_fallback)
        self.assertFalse(w.cuia_arrow_down())
        self.assertTrue(w.cuia_arrow_down(["B"]))
        self.assertEqual(w._sections[w.active_section_idx].title, "Osc")

        # Jump to More -> fallback screen renders only non-operator extra params (op1_enable stays in Osc!)
        w.select_section(len(w._sections) - 1)
        self.assertTrue(w.is_fallback_page)
        extra_syms = {z.symbol for s in w._sections[-1].subpages for z in s.controls}
        self.assertNotIn("op1_enable", extra_syms)
        self.assertEqual(extra_syms, {"mono_mode", "portamento_mode", "portamento_time"})
        kinds = {hb[4] for hb in w.hitboxes}
        self.assertIn("toggle", kinds)
        self.assertIn("enum_set", kinds)
        self.assertIn("slider", kinds)

    def test_xy_pad_double_tap_and_eco(self):
        proc, _, w = self._make()
        w.select_section(5)  # Filter
        xy_hb = [hb for hb in w.hitboxes if hb[4] == "xy_pad"][0]
        ev = types.SimpleNamespace(x=xy_hb[0] + 10, y=xy_hb[1] + 10)
        w._on_press(ev)
        self.assertNotAlmostEqual(proc.controllers_dict["cutoff"].value, 1.0, places=2)
        w._on_press(ev)
        self.assertAlmostEqual(proc.controllers_dict["cutoff"].value, 1.0, places=3)

        eco_hb = [hb for hb in w.hitboxes if hb[4] == "eco"][0]
        ev_eco = types.SimpleNamespace(x=(eco_hb[0] + eco_hb[2]) * 0.5, y=(eco_hb[1] + eco_hb[3]) * 0.5)
        w._on_press(ev_eco)
        self.assertEqual(proc.controllers_dict["number_of_voices"].value, 8)
        w._on_press(ev_eco)
        self.assertEqual(proc.controllers_dict["number_of_voices"].value, 16)

    def test_algo_stepper_and_lfo_wave_icons(self):
        proc, _, w = self._make()
        # Algo stepper ▶ advances algorithm 1 -> 2
        nxt_hb = [hb for hb in w.hitboxes if hb[4] == "algo_step" and hb[5] == 1][0]
        w._on_press(types.SimpleNamespace(x=(nxt_hb[0] + nxt_hb[2]) * 0.5, y=(nxt_hb[1] + nxt_hb[3]) * 0.5))
        self.assertEqual(w._alg_num(), 2)

        # LFO: Mode renders 6 waveform icon buttons + bipolar Transpose
        w.select_page("LFO: Mode")
        w.redraw()
        wave_hbs = [hb for hb in w.hitboxes if hb[4] == "enum_set" and hb[5]["zctrl"].symbol == "lfo_waveform"]
        self.assertEqual(len(wave_hbs), 6)
        # Tap 4th wave (Square, index 3)
        hb3 = wave_hbs[3]
        w._on_press(types.SimpleNamespace(x=(hb3[0] + hb3[2]) * 0.5, y=(hb3[1] + hb3[3]) * 0.5))
        self.assertEqual(proc.controllers_dict["lfo_waveform"].value, 3)

    def test_algo_center_tap_opens_picker_and_selects(self):
        _, _, w = self._make()
        pick_hb = [hb for hb in w.hitboxes if hb[4] == "algo_pick"][0]
        w._on_press(types.SimpleNamespace(x=(pick_hb[0] + pick_hb[2]) * 0.5, y=(pick_hb[1] + pick_hb[3]) * 0.5))
        self.assertIsNotNone(w._picker)
        # Go to page 2 and select Alg 22 (index 21)
        nxt_pg = [hb for hb in w.hitboxes if hb[4] == "picker_page" and hb[5] == 1][0]
        w._on_press(types.SimpleNamespace(x=(nxt_pg[0] + nxt_pg[2]) * 0.5, y=(nxt_pg[1] + nxt_pg[3]) * 0.5))
        item21 = [hb for hb in w.hitboxes if hb[4] == "picker_item" and hb[5] == 21][0]
        w._on_press(types.SimpleNamespace(x=(item21[0] + item21[2]) * 0.5, y=(item21[1] + item21[3]) * 0.5))
        self.assertIsNone(w._picker)
        self.assertEqual(w._alg_num(), 22)


if __name__ == "__main__":
    unittest.main()
