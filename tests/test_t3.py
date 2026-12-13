"""The optional simulator suite runs when MASTERHUBD points to a T3 build."""
import json
import os
import runpy
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

import tomlkit
from test_apply import ROOT, THEMES, omh, plan

change = runpy.run_path(str(ROOT / "bin/omarchy-masterhub-t3"))["change"]
DESK = """# Keep this comment
[[profile]]
name = "Desktop"
[[profile.page]]
name = "Main"
[[profile.page.key]]
index = 14
press = {page="next"}
"""
ARGS = ("T3 Code", "com.t3tools.T3Code", "Desktop")


class DesktopProfile(unittest.TestCase):
    def test_profile_round_trip(self):
        installed = change(DESK, "install", *ARGS)
        self.assertEqual(installed, change(installed, "install", *ARGS))
        self.assertIn("# Keep this comment", installed)
        self.assertEqual(tomllib.loads(installed)["profile"][1]["apps"], [ARGS[1]])
        edited = change(installed, "install", ARGS[0], "dev.t3", ARGS[2])
        self.assertEqual(tomllib.loads(edited)["profile"][1]["apps"], ["dev.t3"])
        self.assertEqual(tomllib.loads(change(edited, "remove", *ARGS)), tomllib.loads(DESK))
        self.assertEqual(change(DESK, "remove", *ARGS), DESK)

    def test_preserves_custom_profiles(self):
        installed = change(DESK, "install", *ARGS)
        for text in [installed.replace("Managed by", "Created by"),
                     installed + "\n[[profile.page.key]]\nindex = 4\n"]:
            for command in ("install", "remove"):
                with self.assertRaises(ValueError):
                    change(text, command, *ARGS)
        with self.assertRaises(ValueError):
            change(DESK, "install", "Other", "dev.t3", "Missing")

    def test_link_ownership(self):
        with tempfile.TemporaryDirectory() as home:
            def install(*args):
                subprocess.run([ROOT / "install.sh", *args], env=dict(os.environ, HOME=home),
                               check=True, capture_output=True)
            install()
            install()
            command = Path(home) / ".local/bin/omarchy-masterhub-t3"
            self.assertTrue(command.is_symlink())
            command.unlink()
            command.write_text("mine")
            install("--remove")
            install("--remove")
            self.assertEqual(command.read_text(), "mine")
            self.assertFalse(any(path.is_symlink() for path in Path(home).rglob("*")))

    @unittest.skipUnless(THEMES and os.getenv("MASTERHUBD"), "set MASTERHUBD to test rendered themes")
    def test_render_stock_themes(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            image = Path(tmp) / "board.png"
            font = omh.font_file()
            distinct = set()
            for theme in THEMES:
                with self.subTest(theme=theme.parent.name):
                    doc = tomlkit.parse(change(DESK, "install", *ARGS))
                    p = plan(theme)
                    leds = omh.led_zones(theme.parent, p)
                    omh.apply_to_config(doc, p, leds, font, omh.Writer({}))
                    config.write_text(tomlkit.dumps(doc))
                    stream = [{"demo": 500}, {"input": ["roller", 1, "away"]}, {"render": str(image)}]
                    subprocess.run([os.environ["MASTERHUBD"], "t3-sim", config], check=True,
                                   input="".join(json.dumps(e)+"\n" for e in stream), text=True,
                                   stdout=subprocess.PIPE, timeout=10)
                    pixels = subprocess.check_output(["magick", image, "-depth", "8", "rgb:-"])
                    self.assertEqual(len(pixels), 652 * 278 * 3)
                    def pixel(x, y):
                        offset = (652*y+x)*3
                        return pixels[offset:offset+3]
                    self.assertEqual(pixel(10, 260).hex(), leds["base"].lstrip("#").lower())
                    distinct.add(pixel(105, 17))
                    for i in range(15):
                        x, y = 8 + i % 5 * 76, 16 + i // 5 * 76
                        self.assertTrue(any(min(pixel(x+u, y+v)) > 155 for u in range(3, 69)
                                            for v in range(10, 48)), f"missing label on key {i}")
                        self.assertFalse(any(min(pixel(x+u, y+v)) > 155 for u in (0, 71)
                                             for v in range(9, 65)), f"clipped key {i}")
            self.assertGreaterEqual(len(distinct), min(8, len(THEMES)))
