from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .akuten import AkutenError, Document

XDG_CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
XDG_DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))

CONFIG_DIR = XDG_CONFIG / "draugr"
CONFIG_FILE = CONFIG_DIR / "config.AKUTEN"
DATA_DIR = XDG_DATA / "draugr"
STATE_FILE = DATA_DIR / "state.json"
BLOB_DIR = DATA_DIR / "blobs"
BUTTON_FILE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "draugr-button"

APP_ID = "io.draugr.Draugr"
NAMESPACE = "draugr"


@dataclass
class Palette:
    bg: str = "#201b14"
    surface: str = "#2e271d"
    fg: str = "#e8e0d0"
    muted: str = "#9c917c"
    dim: str = "#6f6655"
    accent: str = "#c8d184"
    danger: str = "#ff2a54"
    border: str = "#4a4234"


@dataclass
class Config:
    edge: str = "right"
    width: int = 320
    max_height: float = 0.7
    strip_width: int = 3
    opacity: float = 0.8
    radius: int = 6
    font: str = "JetBrainsMono Nerd Font, JetBrains Mono, monospace"
    font_size: int = 12
    auto_collapse_ms: int = 1200
    linger_after_drop_ms: int = 2500
    remove_on_drag_out: bool = False
    drag_out_action: str = "copy"
    slide_ms: int = 180
    shake: bool = True
    shake_requires_grab: bool = True
    shake_reversals: int = 4
    shake_travel: int = 40
    shake_window_ms: int = 600
    palette: Palette = field(default_factory=Palette)


DEFAULT_CONFIG = """\
;; AKUTEN 1
# Draugr
My settings for Draugr. Only the `!:` parts count, everything else is a note.
Every option can be left out. Restart Draugr to apply changes.

## Panel
Screen edge the drawer lives on, `right` or `left`.
!:=panel.edge=right=:!
Drawer width in logical pixels.
!:=panel.width=320=:!
The drawer grows with its content up to this fraction of the screen.
!:=panel.height.max=0.7=:!
Width of the invisible edge strip that catches drags.
!:=panel.strip.width=3=:!
Background opacity.
!:=panel.opacity=0.8=:!
Corner radius on the side facing the screen.
!:=panel.radius=6=:!

## Font
!:.font.family=JetBrainsMono Nerd Font, JetBrains Mono, monospace.:!
!:=font.size=12=:!

## Opening and closing
All durations are in milliseconds.
!:=animation.duration=180=:!
Close this long after the pointer leaves, and this long after a drop.
!:=close.delay=1200=:!
!:=close.delay.drop=2500=:!

## Dragging out
With `copy` targets always copy. With `move` they may move the file, and the shelf item goes stale.
!:=drag.out.action=copy=:!
Remove an item from the shelf after dragging it out. Ctrl-drag keeps it.
!:=drag.out.remove=off=:!

## Shake
Shake the pointer left and right to summon the panel.
!:=shake.enable=on=:!
Only while the left button is held.
!:=shake.requires.grab=on=:!
Direction changes needed, the minimum pixels between them, and the time for all of it.
!:=shake.reversals=1=:!
!:=shake.travel=10=:!
!:=shake.window=100=:!

## Colors
!:=accent=#c8d184=:!

!:=color.background=#201b14=:!
!:=color.surface=#2e271d=:!
!:=color.text=#e8e0d0=:!
!:=color.muted=#9c917c=:!
!:=color.dim=#6f6655=:!
!:=color.accent=$accent=:!
!:=color.danger=#ff2a54=:!
!:=color.border=#4a4234=:!
"""

OPTIONS = {
    "panel.edge": "edge",
    "panel.width": "width",
    "panel.height.max": "max_height",
    "panel.strip.width": "strip_width",
    "panel.opacity": "opacity",
    "panel.radius": "radius",
    "font.family": "font",
    "font.size": "font_size",
    "animation.duration": "slide_ms",
    "close.delay": "auto_collapse_ms",
    "close.delay.drop": "linger_after_drop_ms",
    "drag.out.action": "drag_out_action",
    "drag.out.remove": "remove_on_drag_out",
    "shake.enable": "shake",
    "shake.requires.grab": "shake_requires_grab",
    "shake.reversals": "shake_reversals",
    "shake.travel": "shake_travel",
    "shake.window": "shake_window_ms",
}
COLORS = {
    "color.background": "bg",
    "color.surface": "surface",
    "color.text": "fg",
    "color.muted": "muted",
    "color.dim": "dim",
    "color.accent": "accent",
    "color.danger": "danger",
    "color.border": "border",
}
WORDS = {"panel.edge": ("right", "left"), "drag.out.action": ("copy", "move")}
SWITCH = {"on": True, "yes": True, "true": True, "1": True, "off": False, "no": False, "false": False, "0": False}


def _convert(name: str, default: object, value: str) -> object:
    if name in COLORS:
        if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return value
        want = "a color such as #ff2a54"
    elif name in WORDS:
        if value.lower() in WORDS[name]:
            return value.lower()
        want = " or ".join(WORDS[name])
    elif isinstance(default, bool):
        if value.lower() in SWITCH:
            return SWITCH[value.lower()]
        want = "on or off"
    elif isinstance(default, int):
        if re.fullmatch(r"[+-]?[0-9]+", value):
            return int(value)
        want = "a whole number"
    elif isinstance(default, float):
        try:
            if math.isfinite(number := float(value)):
                return number
        except ValueError:
            pass
        want = "a number"
    else:
        if value:
            return value
        want = "a value"
    raise AkutenError(f'{name} needs {want}, not "{value}"')


def load() -> Config:
    """Lines with mistakes are reported and skipped, as in NaitreHUD."""
    cfg = Config()
    try:
        doc = Document(CONFIG_FILE)
    except FileNotFoundError:
        return cfg
    except OSError as err:
        print(f"draugr: cannot read {CONFIG_FILE}: {err.strerror}", file=sys.stderr)
        return cfg
    for name, item in doc.items.items():
        if "." not in name or item.type == "function":  # a name without a dot is a variable of the user
            continue
        target, attr = (cfg.palette, COLORS[name]) if name in COLORS else (cfg, OPTIONS.get(name))
        try:
            if attr is None:
                raise AkutenError(f"unknown option {name}")
            setattr(target, attr, _convert(name, getattr(target, attr), doc.value(item)))
        except AkutenError as err:
            doc.error(item.where, err)
    for error in doc.errors:
        print(f"draugr: {error}", file=sys.stderr)
    cfg.strip_width = max(1, cfg.strip_width)
    cfg.opacity = min(1.0, max(0.0, cfg.opacity))
    return cfg


def write_default() -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(DEFAULT_CONFIG)
    return CONFIG_FILE
