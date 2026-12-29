from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from . import mango
from .config import BUTTON_FILE, NAMESPACE, XDG_CONFIG, write_default


@dataclass
class Target:
    main: Path
    snippet: Path
    source_line: str
    bind: str
    text: str  # with {exe} and {bind}
    reload: str
    create_main: bool = False


HYPRLAND = Target(
    main=XDG_CONFIG / "hypr" / "hyprland.conf",
    snippet=XDG_CONFIG / "hypr" / "pluto.conf",
    source_line="source = ~/.config/hypr/pluto.conf",
    bind="SUPER SHIFT, Z",
    reload="hyprctl reload",
    create_main=True,
    text=f"""\
# pluto — drop shelf for Wayland. Managed by `pluto install`; edit freely.
layerrule = blur on, match:namespace ^{NAMESPACE}$
layerrule = ignore_alpha 0.2, match:namespace ^{NAMESPACE}$
layerrule = no_anim on, match:namespace ^{NAMESPACE}$

bind = {{bind}}, exec, {{exe}} toggle
exec-once = {{exe}}

# Left-button state so a shake only counts while something is grabbed.
# Non-consuming: clicks still reach the app under the pointer.
bindn = , mouse:272, exec, printf 1 > {BUTTON_FILE}
bindrn = , mouse:272, exec, printf 0 > {BUTTON_FILE}
""",
)

# Without a user config both of these read the one in /etc, which a new file would replace. So never create it.
MANGO = Target(
    main=XDG_CONFIG / "mango" / "config.conf",
    snippet=XDG_CONFIG / "mango" / "pluto.conf",
    source_line="source=./pluto.conf",
    bind="SUPER+SHIFT,z",
    reload="mmsg dispatch reload_config",
    text=f"""\
# pluto — drop shelf for Wayland. Managed by `pluto install`; edit freely.
layer_rule=no_animation:1,no_shadow:1,layer_name:^{NAMESPACE}$
bind={{bind}},spawn,{{exe}} toggle
exec_once={{exe}}
""",
)

NAITRE = Target(
    main=XDG_CONFIG / "naitre" / "config.AKUTEN",
    snippet=XDG_CONFIG / "naitre" / "pluto.AKUTEN",
    source_line="!:.include=pluto.AKUTEN.:!",
    bind="Super + Shift + z",
    reload="hud-msg dispatch reload_config",
    text=f"""\
;; AKUTEN 1
pluto, a drop shelf for Wayland. Managed by `pluto install`; edit freely.

!:< pluto_layer:layers
  ^{NAMESPACE}$ -> animate=off, shadow=off
>:!

!:< pluto_keys:keys
  {{bind}} -> run {{exe}} toggle
>:!

!:< pluto_startup:startup
  {{exe}}
>:!
""",
)


def target() -> Target:
    if mango.socket_path():
        return NAITRE if os.environ.get("NAITRE_INSTANCE_SIGNATURE") else MANGO
    return HYPRLAND


def _add_source_line(t: Target) -> None:
    main_text = t.main.read_text() if t.main.exists() else ""
    if t.source_line in main_text:
        print(f"{t.main} already sources the snippet")
        return
    try:
        if not t.create_main and not t.main.exists():
            raise FileNotFoundError("no such file")
        with t.main.open("a") as fh:
            fh.write(("" if main_text.endswith("\n") or not main_text else "\n") + f"\n{t.source_line}\n")
    except OSError as err:  # for example a read-only link into the Nix store
        print(f"cannot change {t.main} ({err.strerror or err}); add this line to your config yourself:\n  {t.source_line}")
        return
    print(f"added '{t.source_line}' to {t.main}")


def run(args: list[str]) -> int:
    t = target()
    bind = t.bind
    if args[:1] == ["--bind"] and len(args) > 1:
        bind = args[1]
    elif args:
        print(f"usage: pluto install [--bind '{t.bind}']", file=sys.stderr)
        return 2

    exe = shutil.which("pluto") or os.path.abspath(sys.argv[0])
    t.snippet.parent.mkdir(parents=True, exist_ok=True)
    t.snippet.write_text(t.text.format(exe=exe, bind=bind))
    print(f"wrote {t.snippet}")
    _add_source_line(t)

    print(f"config: {write_default()}")
    print(f"\nnext: {t.reload}   (then drag something to the screen edge, or press {bind})")
    return 0
