"""Run: python3 -m unittest discover tests   (needs python-tomlkit; uses Omarchy's stock themes)"""
import json, tomllib, unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
loader = SourceFileLoader("omh", str(ROOT / "bin/omarchy-masterhub-apply"))
omh = module_from_spec(spec_from_loader("omh", loader)); loader.exec_module(omh)
THEMES = sorted(Path("/usr/share/omarchy/themes").glob("*/colors.toml"))
TPL = (ROOT / "themed/openmasterhub.toml.tpl").read_text()
APP_TPL = (ROOT / "themed/openmasterhub-app.json.tpl").read_text()


def plan(colors_toml):
    return tomllib.loads(omh.render(TPL, tomllib.loads(colors_toml.read_text())))


@unittest.skipUnless(THEMES, "Omarchy stock themes not installed")
class EveryStockTheme(unittest.TestCase):
    def test_keys_are_readable_and_distinct(self):
        for t in THEMES:
            with self.subTest(theme=t.parent.name):
                p = plan(t)
                roles, texts, _, closest = omh.key_colours(p)
                self.assertEqual(set(roles), set(omh.ROLES))
                for r in omh.ROLES:
                    self.assertGreaterEqual(omh.contrast(roles[r], texts[r]), 4.5, r)
                self.assertGreaterEqual(closest, omh.MIN_APART)

    def test_colours_are_deterministic(self):
        for t in THEMES[:5]:
            self.assertEqual(omh.key_colours(plan(t)), omh.key_colours(plan(t)))

    def test_app_theme_renders_to_valid_json(self):
        for t in THEMES:
            with self.subTest(theme=t.parent.name):
                colors = tomllib.loads(t.read_text())
                data = json.loads(omh.render(APP_TPL, colors))
                self.assertIn(data["appearance"], ("dark", "light"))
                for k, v in data["tokens"]["color"].items():
                    self.assertRegex(v, r"^#[0-9a-fA-F]{6}$", k)


class Roles(unittest.TestCase):
    def test_role_of(self):
        cases = {
            "media": {"media": "playpause"}, "audio": {"volume": 5},
            "navigation": {"page": "next"}, "profiles": {"profile": "next"},
            "sessions": {"session": 0}, "general": {"launch": "x"},
        }
        for role, press in cases.items():
            self.assertEqual(omh.role_of(press), role, press)

    def test_media_key_press_is_media(self):
        self.assertEqual(omh.role_of({"keys": "playpause"}), "media")
        self.assertEqual(omh.role_of({"keys": "ctrl+c"}), "general")


class Gradient(unittest.TestCase):
    P = {"palette": {"accent": "#ff0000", "blue": "#0000ff"}}

    def test_no_gradient_is_one_colour(self):
        z = omh.led_zones(Path("/nonexistent"), {**self.P, "lighting": {"gradient": "{{ hyprland_active_border }}"}})
        self.assertEqual(z["knob"], z["base"])

    def test_gradient_gives_lists(self):
        z = omh.led_zones(Path("/nonexistent"), {**self.P, "lighting": {"gradient": "rgba(ff0000ee) rgba(0000ffee) 45deg"}})
        self.assertEqual(len(z["knob"]), 3)
        self.assertEqual(len(z["fader"]), 5)

    def test_grey_gradient_ignored(self):
        self.assertIsNone(omh.gradient({"lighting": {"gradient": "rgba(798186ee) rgba(caccccee)"}}))


class NowPlaying(unittest.TestCase):
    def test_light_text_over_cover_art(self):
        pal = {"foreground": "#c0caf5", "bright_foreground": "#ffffff", "background": "#1a1b26", "lighter_background": "#24283b"}
        self.assertEqual(omh.art_text(pal), "#ffffff")
        self.assertTrue(omh.over_art({"widget": {"kind": "now_playing"}}))
        self.assertFalse(omh.over_art({"widget": {"kind": "clock"}}))
        self.assertFalse(omh.over_art({}))


class WriterRules(unittest.TestCase):
    def test_fills_unset_and_own_values(self):
        t = {"background": "#222222"}
        w = omh.Writer({"k": "#222222"})
        w.set(t, "background", "#111111", "k")
        self.assertEqual(t["background"], "#111111")
        w.set(t, "text_color", "#eeeeee", "k2")
        self.assertEqual(t["text_color"], "#eeeeee")

    def test_keeps_hand_set_value(self):
        t = {"background": "#ec4899"}
        w = omh.Writer({"k": "#222222"})
        w.set(t, "background", "#111111", "k", "Terminal")
        self.assertEqual(t["background"], "#ec4899")
        self.assertEqual(w.kept, ["k"])

    def test_reset_by_label(self):
        for reset, expect in [("term", "#111111"), ("", "#111111"), ("browser", "#ec4899")]:
            t = {"background": "#ec4899"}
            omh.Writer({"k": "#222222"}, reset).set(t, "background", "#111111", "k", "Terminal")
            self.assertEqual(t["background"], expect, reset)

    def test_lists_compare_as_values(self):
        t = {"knob": ["#AA0000", "#00aa00", "#0000aa"]}
        w = omh.Writer({"knob": ["#aa0000", "#00aa00", "#0000aa"]})
        w.set(t, "knob", ["#111111"] * 3, "knob")
        self.assertEqual(t["knob"], ["#111111"] * 3)


if __name__ == "__main__":
    unittest.main()
