"""Synthetic review streams only. Never open a user's library or hub."""

import base64
import io
import json
import os
import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

module = runpy.run_path(str(Path(__file__).resolve().parents[1] / "bin/omarchy-masterhub-omatags"))
Review = module["Review"]
snapshot = module["snapshot"]
names = ["Home/Kitchen/Renovation", "Café", "Inbox", "年", "Work"]


def slots(checked=()):
    return [
        {"label": name, "locked": i == 2, "checked": i == 2 or i in checked} for i, name in enumerate(names)
    ]


def claim(keys=None, turn=0):
    return {
        "event": "claim",
        "data": {"claim": 8, "owns": {"keys": list(range(5)) if keys is None else keys}, "key_turn": turn},
    }


def key(index, event="down", owner=8):
    return {"event": "input", "data": {"claim": owner, "control": "key", "index": index, "event": event}}


class Tags(unittest.TestCase):
    def setUp(self):
        self.hub = Mock()
        self.hub.claim.return_value = 8
        self.hub.events = []
        self.hub.buf = bytearray()
        self.review = Review(self.hub)
        self.review.update(1, slots())
        self.review.event(claim())

    def test_only_top_row_and_changed_keys(self):
        self.hub.claim.assert_called_once_with("Omatags review", {"keys": list(range(5))}, 400)
        calls = self.hub.call.call_args_list
        self.assertEqual([c.kwargs["target"] for c in calls], list(range(5)))
        for c in calls:
            self.assertEqual(c.args, ("frame",))
            self.assertTrue(base64.b64decode(c.kwargs["jpeg"], validate=True).startswith(b"\xff\xd8"))
        before = calls[1].kwargs["jpeg"]
        self.review.update(2, slots([1]))
        self.assertEqual(len(calls), 6)
        self.assertEqual(calls[-1].kwargs["target"], 1)
        self.assertNotEqual(before, calls[-1].kwargs["jpeg"])
        self.review.event(claim(turn=180))
        self.assertEqual(len(calls), 11)

    def test_stage_only(self):
        for rev, (index, selected) in enumerate([(0, [0]), (1, [0, 1]), (0, [1])], 1):
            self.assertEqual(
                self.review.event(key(index)), {"version": 1, "revision": rev, "toggle": index + 1}
            )
            self.assertIsNone(self.review.event(key(index)))
            self.review.update(rev + 1, slots(selected))
            self.assertIsNone(self.review.event(key(index)))
            self.assertIsNone(self.review.event(key(index, "up")))
        self.assertEqual(self.review.slots, slots([1]))

    def test_foreign_protected_unused_and_stale(self):
        self.review.update(3, slots([1]))
        self.review.update(2, slots())
        for msg in [key(2), key(5), key(-1), key(0, owner=99), key(0, "up")]:
            self.assertIsNone(self.review.event(msg))
        self.assertEqual(self.review.event(key(0))["revision"], 3)
        self.assertIsNone(self.review.event(key(1)))
        with self.assertRaises(ValueError):
            self.review.update(4, slots()[::-1])

    def test_preemption(self):
        for msg in (claim([0, 1]), {"event": "claims", "data": []}):
            with self.assertRaises(ConnectionError):
                self.review.event(msg)

    def test_invalid_stream(self):
        data = {"version": 1, "revision": 1, "slots": slots()}
        self.assertEqual(snapshot(json.dumps(data)), (1, slots()))
        for delta in [
            {"version": 2},
            {"revision": True},
            {"slots": []},
            {"slots": slots() * 2},
            {"slots": [{"label": "", "checked": False, "locked": False}]},
            {"slots": [{"label": "X", "checked": 0, "locked": False}]},
        ]:
            with self.assertRaises(ValueError):
                snapshot(json.dumps(data | delta))

    def test_lock_unknown_and_eof(self):
        for lock in [True, None, False]:
            fd, write = os.pipe()
            os.close(write)
            with os.fdopen(fd) as reader:
                hub = Mock(events=[], buf=bytearray(), sock=fd)
                output = io.StringIO()
                module["serve"](hub, reader.fileno(), output, Mock(return_value=lock))
                hub.claim.assert_not_called()
                self.assertEqual(output.getvalue(), "")

    def test_lock_between_draw_and_press(self):
        hub = Mock(events=[True], buf=bytearray())
        hub.claim.return_value = 8
        hub.event.side_effect = [(1, claim()), (2, key(0))]
        output = io.StringIO()
        state = json.dumps({"version": 1, "revision": 1, "slots": slots()}).encode() + b"\n"
        with (
            patch("select.select", side_effect=[([10], [], []), ([], [], [])]),
            patch("os.read", return_value=state),
        ):
            module["serve"](hub, 10, output, Mock(side_effect=[False, True]))
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(hub.call.call_count, 5)
