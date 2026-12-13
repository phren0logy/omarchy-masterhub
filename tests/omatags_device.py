#!/usr/bin/python3
"""Headless check.sh fixture. Feed the real helper through isolated fake hub IPC."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

if not (Path.home() / "test-device").exists():
    sys.exit()

helper = Path(__file__).resolve().parents[1] / "bin/omarchy-masterhub-omatags"


def compositor(server):
    while True:
        conn, _ = server.accept()
        with conn:
            assert conn.recv(128) == b"j/monitors"
            conn.sendall(b'[{"solitaryBlockedBy":[]}]')


def listen(path):
    server = socket.socket(socket.AF_UNIX)
    server.bind(str(path))
    server.listen()
    return server


with tempfile.TemporaryDirectory() as tmp:
    runtime = Path(tmp)
    hypr = runtime / "hypr/test"
    hypr.mkdir(parents=True)
    threading.Thread(target=compositor, args=(listen(hypr / ".socket.sock"),), daemon=True).start()
    server = listen(runtime / "openmasterhub.sock")
    server.settimeout(3)
    env = dict(os.environ, XDG_RUNTIME_DIR=tmp, HYPRLAND_INSTANCE_SIGNATURE="test")
    with subprocess.Popen([helper], env=env) as proc:
        conn, _ = server.accept()
        conn.settimeout(3)

        def send(**msg):
            conn.sendall((json.dumps(msg) + "\n").encode())

        with conn, conn.makefile() as stream:
            frames = {}
            # After each redraw, send the next physical press. First press
            # the protected slot. It should never cause a repaint.
            steps = iter([0, 1, 0])
            for line in stream:
                msg = json.loads(line)
                params = msg["params"]
                if msg["method"] == "claim":
                    assert params["controls"] == {"keys": list(range(5))}
                    send(event="claim", data={"claim": 7, "owns": params["controls"], "key_turn": 90})
                    send(id=msg["id"], result={"claim": 7})
                    continue
                assert msg["method"] == "frame"
                frames[params["target"]] = params["jpeg"]
                send(id=msg["id"], result=None)
                if len(frames) < 3:
                    continue
                index = next(steps, None)
                if index is None:
                    break
                for key in [2, index]:
                    for event in ("down", "down", "up"):
                        send(event="input", data={"claim": 7, "index": key, "event": event, "control": "key"})
        proc.wait(timeout=3)
