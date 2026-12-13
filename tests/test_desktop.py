"""No physical inputs, desktop changes or connections to the user's daemon."""

import base64
import os
import runpy
import shutil
import subprocess
import tempfile
import time
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import Mock, patch

import tomllib

ROOT = Path(__file__).resolve().parents[1]
loader = SourceFileLoader("desktop", str(ROOT / "bin/omarchy-masterhub-desktop"))
d = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(d)
stock = sorted(Path("/usr/share/omarchy/themes").glob("*/colors.toml"))
daemon = os.environ.get("MASTERHUBD") or shutil.which("masterhubd")
CONFIG = """backlight = 75
[[profile]]
name = "Desktop"
[[profile.folder]]
name = "More"
[[profile.folder.key]]
index = 1
label = "Files"
press = {cmd = "files"}
"""


def button(index, event="down", control="key"):
    return {"index": index, "control": control, "event": event, "claim": 1, "serial": "test"}


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.h = Mock()
        self.h.claim.side_effect = range(1, 20)
        self.h.call.side_effect = lambda method, **kw: {
            "get_config": CONFIG,
            "get_state": {"profile": "Desktop"},
        }.get(method)
        self.w = d.Desktop(self.h)

    def test_lock_state(self):
        def monitor(*blocks):
            return {"solitaryBlockedBy": list(blocks)}

        for monitors in ([], [{}], [monitor("WORKSPACE")]):
            self.assertIsNone(d.lock_state(monitors))
        self.assertIs(d.lock_state([monitor("WORKSPACE"), monitor("WINDOWED")]), False)
        self.assertIs(d.lock_state([monitor(), monitor("LOCK")]), True)
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(d.locked())

    def test_status(self):
        for result, expected in [
            (b'{"enabled":false}', False),
            (b'{"enabled":true}', True),
            (b"{}", None),
            (b"?", None),
        ]:
            with patch.object(subprocess, "check_output", return_value=result):
                self.assertIs(d.nightlight(), expected)

    def test_lock_holds_through_release(self):
        self.w.update(True, True)
        self.w.update(True, False)
        self.h.claim.assert_called_once_with("Omarchy lock", d.ALL, 2147483647)
        self.assertEqual(len(self.h.call.call_args_list), 10)
        self.h.call.assert_any_call("backlight", claim=1, level=0)
        for c in self.h.call.call_args_list[1:]:
            self.assertEqual(c.kwargs["mode"], "off")
        for key in (1, 2):
            self.w.event({"event": "input", "data": button(key)})
        self.w.event({"event": "input", "data": button(1, "up")})
        self.w.update(False, False)
        self.assertEqual(self.w.privacy, 1)
        self.w.event({"event": "input", "data": button(2, "up")})
        self.w.update(False, False)
        self.h.call.assert_called_with("release", claim=1)

    def test_unplug_and_revoke(self):
        self.w.update(True, False)
        self.w.event({"event": "claims", "data": []})
        self.assertEqual(self.w.privacy, 1)
        self.w.event({"event": "claims", "data": [{"claim": 1}]})
        self.w.event({"event": "claims", "data": []})
        self.w.update(True, False)
        self.assertEqual(self.w.privacy, 2)
        self.w.event({"event": "input", "data": button(1) | {"claim": 2}})
        self.w.event({"event": "modules", "data": []})
        self.w.update(False, False)
        self.assertIsNone(self.w.privacy)

    def test_limits_and_inheritance(self):
        config = {
            "backlight": {"keypad": 9, "dial": 60},
            "leds": {"brightness": 5},
            "profile": [
                {"name": "a", "leds": {"brightness": {"base": 0}}},
                {"name": "b", "base": "a", "leds": {"brightness": {"knob": [4, 40, 3]}}},
            ],
        }
        self.assertEqual(d.lighting(config, "b"), (9, [0, 4, 12, 3, 5, 5, 5, 5, 5]))
        self.assertEqual(d.lighting({}, None), (20, [12] * 9))

    def test_dim_refresh_and_lock(self):
        self.w.update(False, True)
        self.w.update(False, True)
        self.h.claim.assert_called_once_with("Omarchy nightlight", {"leds": d.ZONES}, -100)
        self.h.call.assert_any_call("backlight", claim=1, level=20)
        for leds in ([], d.ZONES):
            self.w.event({"event": "claim", "data": {"claim": 1, "owns": {"leds": leds}}})
        self.w.update(False, True)
        self.assertEqual(self.w.dim, 2)
        self.w.event({"event": "config_changed"})
        self.w.update(False, True)
        self.assertEqual(self.w.dim, 3)
        self.w.update(True, True)
        self.assertIsNone(self.w.dim)
        self.w.update(False, True)
        self.assertEqual(self.w.dim, 5)
        self.w.update(False, False)
        self.h.call.assert_called_with("release", claim=5)
        self.assertFalse(any(c.args[0] == "set_config" for c in self.h.call.call_args_list))

    def test_launcher(self):
        new = d.launcher(CONFIG, False)
        self.assertEqual(d.launcher(new, False), new)
        self.assertEqual(tomllib.loads(d.launcher(new, True)), tomllib.loads(CONFIG))
        for text in ("", CONFIG.replace("index = 1", "index = 2")):
            with self.assertRaises(ValueError):
                d.launcher(text, False)
        with self.assertRaises(ValueError):
            d.launcher(new.replace("Themes", "Custom"), True)

    def test_review_guard_and_reset(self):
        b = d.Browser(["a", "b", "c"], "b")
        b.ready = 10
        self.assertIsNone(b.input(button(14), 9))
        b.input(button(0, "down", "dial"), 10)
        self.assertTrue(b.confirm)
        b.input(button(0, "cw", "dial"), 11)
        self.assertFalse(b.confirm)
        self.assertEqual(b.slug, "c")
        b.input(button(11), 12)
        self.assertEqual(b.slug, "a")
        b.input(button(10), 13)
        self.assertEqual(b.slug, "c")
        b.input(button(13), 14)
        self.assertEqual(b.slug, "b")
        self.assertEqual(b.input(button(0), 15), "exit")

    def test_preview_inputs(self):
        owned = {"event": "claim", "data": {"claim": 1, "owns": d.SCREENS, "key_turn": 0, "dial_turn": 90}}
        for inputs, expected in [
            ([11, 14, 14], "b"),
            ([14, 11, 14, 0], None),
            ([14, 0], None),
            ([14, -1], None),
        ]:
            hub = Mock()
            hub.call.side_effect = self.h.call.side_effect
            hub.claim.return_value = 1
            events = [owned] + [
                {"event": "input", "data": button(k)}
                if k >= 0
                else {"event": "claim", "data": {"claim": 1, "owns": {}}}
                for k in inputs
            ]
            hub.event.side_effect = [(float("inf"), m) for m in events]
            with (
                patch.object(d, "locked", return_value=False),
                patch.object(d, "nightlight", return_value=False),
                patch.object(d, "available", return_value={"a": None, "b": None}),
                patch.object(d, "paint"),
                patch.dict(d.theme, THEME=Path("/nonexistent/theme"), font_family=lambda: "sans"),
            ):
                self.assertEqual(d.preview(hub), expected)

    @unittest.skipUnless(stock, "No stock themes")
    def test_all_faces(self):
        renderer = runpy.run_path(str(ROOT / "lib/preview.py"))
        for i, path in enumerate(stock):
            with self.subTest(theme=path.parent.name):
                h = Mock()
                b = d.Browser([path.parent.name], "")
                b.confirm = bool(i % 2)
                d.paint(
                    h,
                    1,
                    b,
                    path.parent,
                    renderer["frames"],
                    "sans",
                    (90 * (i % 4), 90 * ((i + 1) % 4)),
                    [12] * 9,
                )
                calls = h.call.call_args_list
                self.assertEqual(len(calls), 25)
                self.assertEqual([c.kwargs["target"] for c in calls[:16]], list(range(15)) + [255])
                for c in calls[:16]:
                    image = renderer["GdkPixbuf"].PixbufLoader.new_with_type("jpeg")
                    image.write(base64.b64decode(c.kwargs["jpeg"], validate=True))
                    image.close()
                    pix = image.get_pixbuf()
                    size = 240 if c.kwargs["target"] == 255 else 72
                    self.assertEqual((pix.get_width(), pix.get_height()), (size, size))

    def test_apply_rechecks_lock_after_closing(self):
        for selected, locked, apply in [
            (None, False, False),
            ("test", None, False),
            ("test", True, False),
            ("test", False, True),
        ]:
            with (
                patch.object(d, "Hub") as client,
                patch.object(d, "preview", return_value=selected),
                patch.object(d, "locked", return_value=locked),
                patch.object(subprocess, "run") as run,
                patch.object(d.sys, "argv", ["desktop", "preview"]),
            ):
                d.main()
                client.return_value.__exit__.assert_called_once()
                if apply:
                    run.assert_called_once_with(["omarchy-theme-set", "test"], check=True)
                else:
                    run.assert_not_called()

    def test_preview_timeout_and_unknown_lock(self):
        for lock in (False, None, True):
            with (
                patch.object(d, "locked", return_value=lock),
                patch.object(d, "nightlight", return_value=False),
                patch.object(d, "available", return_value={"a": None}),
                patch.object(d, "paint") as paint,
                patch.dict(d.theme, THEME=Path("/nonexistent/theme"), font_family=lambda: "sans"),
                patch.object(d.time, "monotonic", side_effect=[0, 46]),
            ):
                self.assertIsNone(d.preview(self.h))
                paint.assert_not_called()
                self.assertEqual(self.h.claim.call_count, int(lock is False))
                self.h.reset_mock()

    def test_hyprland_socket(self):
        import socket
        import threading

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, XDG_RUNTIME_DIR=tmp, HYPRLAND_INSTANCE_SIGNATURE="test"),
        ):
            path = Path(tmp) / "hypr/test/.socket.sock"
            path.parent.mkdir(parents=True)
            self.assertIsNone(d.locked())
            with socket.socket(socket.AF_UNIX) as server:
                server.bind(str(path))
                server.listen()
                server.settimeout(2)

                def send_state():
                    for data in (b'[{"solitaryBlockedBy":["LOCK"]}]', b'[{"solitaryBlockedBy":[]}]', b"bad"):
                        conn, _ = server.accept()
                        with conn:
                            if conn.recv(100) == b"j/monitors":
                                conn.sendall(data)

                thread = threading.Thread(target=send_state)
                thread.start()
                self.assertEqual([d.locked() for _ in range(3)], [True, False, None])
                thread.join(3)
                self.assertFalse(thread.is_alive())

    def test_watch_unknown_then_unlock(self):
        with (
            patch.object(d, "locked", side_effect=[None, True, False]),
            patch.object(d, "nightlight", return_value=False),
            patch.object(self.h, "event", side_effect=[None, None, ConnectionError]),
            patch.object(d.time, "monotonic", side_effect=[0, 0, 1, 1, 2, 2]),
        ):
            with self.assertRaises(ConnectionError):
                d.watch(self.h)
            self.h.claim.assert_called_once_with("Omarchy lock", d.ALL, 2147483647)
            self.h.call.assert_called_with("release", claim=1)


@unittest.skipUnless(daemon, "No masterhubd")
class IsolatedDaemon(unittest.TestCase):
    def test_claim_priority_restore_and_disconnect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.toml"
            config.write_text(d.launcher(CONFIG, False))
            env = {
                "HOME": tmp,
                "XDG_RUNTIME_DIR": tmp,
                "XDG_CONFIG_HOME": tmp,
                "XDG_STATE_HOME": tmp,
                "PATH": os.environ["PATH"],
                "DBUS_SESSION_BUS_ADDRESS": f"unix:path={tmp}/none",
            }
            with subprocess.Popen(
                [daemon, "--no-modules", "--config", config],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            ) as proc:
                try:
                    path = root / "openmasterhub.sock"
                    for _ in range(150):
                        if proc.poll() is not None:
                            self.fail(proc.stderr.read(300).decode())
                        if path.exists():
                            break
                        time.sleep(0.02)
                    with d.Hub(path) as agent:
                        original = agent.call("get_config")
                        question = agent.claim("Test question", {"keys": [0], "dial": True}, 999999)

                        def claims(expected=None):
                            for _ in range(100):
                                active = {c["claim"]: c["owns"] for c in agent.call("get_claims")}
                                if expected is None or set(active) == expected:
                                    return active
                                time.sleep(0.01)
                            self.fail(f"Expected {expected}, got {set(active)}")

                        with d.Hub(path) as watcher:
                            w = d.Desktop(watcher)
                            w.update(False, True)
                            self.assertEqual(len(claims({question, w.dim})[w.dim]["leds"]), 9)
                            w.update(True, True)
                            active = claims({question, w.privacy})
                            self.assertFalse(active[question].get("dial"))
                            for kind, controls in d.ALL.items():
                                self.assertEqual(active[w.privacy][kind], controls)
                            w.update(False, True)
                            self.assertTrue(claims({question, w.dim})[question]["dial"])
                            while item := watcher.event(0.05):
                                w.event(item[1])
                            self.assertIsNotNone(w.dim)
                            agent.call("release", claim=question)
                            if stock:
                                with d.Hub(path) as browser:
                                    c = browser.claim("Preview", d.SCREENS, 500)
                                    b = d.Browser(["sample"], "")
                                    renderer = runpy.run_path(str(ROOT / "lib/preview.py"))
                                    d.paint(
                                        browser,
                                        c,
                                        b,
                                        stock[0].parent,
                                        renderer["frames"],
                                        "sans",
                                        (0, 0),
                                        [12] * 9,
                                    )
                                    self.assertTrue(claims({w.dim, c})[c]["dial"])
                            w.update(True, False)
                        self.assertEqual(claims(set()), {})
                        self.assertEqual(original, agent.call("get_config"))
                finally:
                    proc.terminate()
                    proc.wait(timeout=4)
