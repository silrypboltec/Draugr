from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

XDG_CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
XDG_DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))

CONFIG_DIR = XDG_CONFIG / "pluto"
CONFIG_FILE = CONFIG_DIR / "config.toml"
DATA_DIR = XDG_DATA / "pluto"
STATE_FILE = DATA_DIR / "state.json"
BLOB_DIR = DATA_DIR / "blobs"
BUTTON_FILE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "pluto-button"

APP_ID = "io.pluto.Pluto"
NAMESPACE = "pluto"


@dataclass
class Palette:
    bg: str = "#1e1e2e"
    surface: str = "#313244"
    fg: str = "#cdd6f4"
    muted: str = "#6c7086"
    dim: str = "#585b70"
    accent: str = "#89b4fa"
    danger: str = "#f38ba8"
    border: str = "#45475a"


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


DEFAULT_CONFIG_TOML = """\
# Options
## Screen edge the drawer lives on: "right" or "left".
edge = "right"
## Drawer width in logical pixels.
width = 320
## Drawer grows with content up to this fraction of the screen.
max_height = 0.7
## Width of the invisible edge strip that catches drags.
strip_width = 3
## Panel background opacity/alpha.
opacity = 0.8
## Corner radius on the screen-facing side
radius = 6
## Font Configuration
font = "JetBrainsMono Nerd Font, JetBrains Mono, monospace"
font_size = 12
## Collapse this long after the pointer leaves.
auto_collapse_ms = 1200
linger_after_drop_ms = 2500
## Remove an item from the shelf after dragging it out (Ctrl-drag keeps it).
remove_on_drag_out = false
## Duration of the Open and Close Animation.
slide_ms = 180
## "copy": targets always copy; "move": the target may move the file (shelf item goes stale).
drag_out_action = "copy"
## Shake the pointer left and right to summon the panel.
shake = true
## Only while the left button is held.
shake_requires_grab = true
## Direction changes needed within 'shake_window_ms'.
shake_reversals = 1
## Minimum pixels per leg of the shake.
shake_travel = 10
shake_window_ms = 100

# Colorscheme
[palette]
bg      = "#1e1e2e"
surface = "#313244"
fg      = "#cdd6f4"
muted   = "#6c7086"
dim     = "#585b70"
accent  = "#89b4fa"
danger  = "#f38ba8"
border  = "#45475a"
"""


def _apply(obj, data: dict) -> None:
    names = {f.name: f.type for f in fields(obj)}
    for key, value in data.items():
        if key in names and key != "palette":
            setattr(obj, key, value)


def load() -> Config:
    cfg = Config()
    if not CONFIG_FILE.exists():
        return cfg
    with CONFIG_FILE.open("rb") as fh:
        data = tomllib.load(fh)
    _apply(cfg, data)
    _apply(cfg.palette, data.get("palette", {}))
    if cfg.edge not in ("right", "left"):
        cfg.edge = "right"
    if cfg.drag_out_action not in ("copy", "move"):
        cfg.drag_out_action = "copy"
    cfg.strip_width = max(1, int(cfg.strip_width))
    cfg.opacity = min(1.0, max(0.0, float(cfg.opacity)))
    return cfg


def write_default() -> Path:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(DEFAULT_CONFIG_TOML)
    return CONFIG_FILE
