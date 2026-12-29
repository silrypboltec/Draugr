"""Mango and its fork NaitreHUD: one JSON request per connection on a Unix socket."""

from __future__ import annotations

import json
import os
import socket


def socket_path() -> str | None:
    # NaitreHUD sets this variable too, next to its own NAITRE_INSTANCE_SIGNATURE.
    path = os.environ.get("MANGO_INSTANCE_SIGNATURE")
    return path if path and os.path.exists(path) else None


def request(path: str, command: str) -> dict:
    """The reply, or {} if there is none. Compositors without the command answer {"success": false, ...}."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(0.2)
            s.connect(path)
            s.sendall(command.encode() + b"\n")
            with s.makefile("rb") as reply:
                data = json.loads(reply.readline())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def cursor(path: str) -> tuple[float, float, bool | None] | None:
    """x, y and whether the left button is down, which only NaitreHUD tells."""
    pos = request(path, "get cursorpos")
    try:
        return float(pos["x"]), float(pos["y"]), pos.get("left_button")
    except (KeyError, TypeError, ValueError):
        return None


def cursor_y_on_monitor(path: str) -> float | None:
    pos = cursor(path)
    if pos is None:
        return None
    x, y, _ = pos
    for m in request(path, "get all-monitors").get("monitors", []):
        if m["x"] <= x < m["x"] + m["width"] and m["y"] <= y < m["y"] + m["height"]:
            return y - m["y"]
    return None
