# Draugr
## pluto - but for NaitreHUD

A place to put things while you're moving them. Drag something to the screen
edge, drop it, go where it needs to go, drag it back out. Works with files,
links, text and images from the browser.

## What it does

The shelf takes files, folders, text, links and images. Files and folders are
kept by reference, so nothing is copied or moved until you drag it somewhere.
Images dragged out of a browser are saved to `~/.local/share/pluto/blobs/`,
so they are still there after you close the tab.

Drag items back out one at a time, select several with `Ctrl` or `Shift`, or
grab the `⋮⋮` handle at the bottom to take everything in one go. Drag-outs copy
by default, so the original file and the shelf item both stay put.

You can drag the panel by its header to put it anywhere on the screen, and pin
it so it stays open while you work in other windows. Clicks outside the panel
still go to whatever is under them.

You can keep more than one shelf. Starting a new one parks the current one
behind the tray icon with everything still on it, and you can switch back any
time. Shelves are saved to disk and come back after a restart.

## Install
`default.nix` is the package and brings its own libraries. From a clone:

```sh
nix profile install -f .
```

or `(pkgs.callPackage /path/to/pluto { })` in your configuration. (`pluto update` does nothing there. Pull and rebuild instead.)

Then the compositor side, on [NaitreHUD](https://github.com/nixpup/NaitreHUD):

```sh
pluto install
hud-msg dispatch reload_config
pluto
```

## General
Your shelves live in `~/.local/share/pluto/`.

`pluto update` does nothing there. Pull and rebuild instead.

## NaitreHUD
`pluto install` writes the following into its newly generated config file:
```md
;; AKUTEN 1
pluto, a drop shelf for Wayland. Managed by `pluto install`; edit freely.

!:< pluto_layer:layers
  ^pluto$ -> animate=off, shadow=off
>:!

!:< pluto_keys:keys
  Super + Shift + z -> run pluto toggle
>:!

!:< pluto_startup:startup
  pluto
>:!
```

And adds this **include** to your `config.AKUTEN` (if present):
```md
!:.include=pluto.AKUTEN.:!
```

If your config does not exist or is read-only, for example because Home Manager
wrote it, the line is printed for you to add yourself.

The panel is blurred if layers are (`blur_layer=1`, `blur.layers=on`).

Shaking needs `get cursorpos` on the IPC socket. On a NaitreHUD from before it
had that command, shaking does nothing, and a hotkey opens the panel at half
height instead of next to the pointer: update NaitreHUD.

A shake counts without a drag too. Set `shake = false` if that
gets in your way. NaitreHUD does tell, no binds needed.

## Other compositors

Everything except shake detection is plain layer-shell and D-Bus, so the panel
and the tray should work on sway, river, niri and similar. Set `shake = false`
in the config and add your own keybind for `pluto toggle`. You will not get the
blur without a compositor rule for it, so you may want to raise `opacity`.

## Controls

Open the panel by dragging something onto the right edge of the screen, by
shaking the mouse left and right while holding something, or with
`Super+Shift+Z` (works mid-drag too).

Inside the panel:

|                            |                                                      |
|----------------------------|------------------------------------------------------|
| drag the header            | move the panel                                       |
| pin icon                   | keep it open                                         |
| double-click the name      | rename the shelf                                     |
| right-click                | menu: switch shelf, new shelf, rename, clear, delete |
| `⋮⋮` in the footer         | drag every item at once                              |
| `delete all` in the footer | empty the shelf                                      |

Keys, while the panel has focus:

|          |                                    |
|----------|------------------------------------|
| `Ctrl+V` | paste the clipboard onto the shelf |
| `Ctrl+C` | copy the selected items            |
| `Ctrl+A` | select everything                  |
| `Enter`  | open the selected items            |
| `Delete` | remove them from the shelf         |
| `Esc`    | close the panel                    |

## Command line

```
pluto              start the daemon
pluto toggle       open or close the panel
pluto show         open it
pluto hide         close it
pluto new          start a new shelf and keep the current one in the tray
pluto add ITEM...  put files, folders, URLs or text on the shelf from a script
pluto quit         stop the daemon
pluto update       upgrade to the latest release and restart the daemon
pluto config       write ~/.config/pluto/config.toml with the defaults
```

<details>
<summary><h2>Configuration</h2></summary>

`pluto config` writes `~/.config/pluto/config.toml`. Every key is optional
and the default colors are catppuccin mocha.

`pluto config` writes `~/.config/pluto/config.toml` with the defaults. Every
key is optional; leave out what you do not want to change. The daemon reads the
file at startup, so restart it (`pluto quit && shelf`) after editing.

```toml
edge = "right"            # "right" or "left"
width = 320               # logical pixels
max_height = 0.7          # of the screen height; the list scrolls past this
strip_width = 3           # the invisible edge strip that catches drags
opacity = 0.8             # panel background alpha; pairs with the blur rule
radius = 6                # corner radius on the side facing the screen
font = "JetBrainsMono Nerd Font, JetBrains Mono, monospace"
font_size = 12
slide_ms = 180            # open/close animation

auto_collapse_ms = 1200   # close this long after the pointer leaves
linger_after_drop_ms = 2500

drag_out_action = "copy"  # "copy": targets always copy
                          # "move": the target may move the file; the shelf item then points nowhere
remove_on_drag_out = false # true: items leave the shelf after a drag-out (Ctrl-drag keeps them)

shake = true              # shake to summon (Hyprland, Mango, NaitreHUD)
shake_requires_grab = true # only while the left button is held
shake_reversals = 4       # direction changes needed
shake_travel = 40         # minimum pixels per leg
shake_window_ms = 600     # the whole shake has to fit in this

[palette]                 # defaults are catppuccin mocha
bg      = "#1e1e2e"
surface = "#313244"
fg      = "#cdd6f4"
muted   = "#6c7086"
dim     = "#585b70"
accent  = "#89b4fa"
danger  = "#f38ba8"
border  = "#45475a"
```

A few notes:

The shake defaults are deliberately on the stiff side. If it never fires for
you, drop `shake_reversals` to 3. If it fires when you did not mean it, raise
`shake_travel`.

`drag_out_action = "move"` offers the move action too. Hyprland picks move
whenever it is offered, so Thunar and friends will move the file, and the item
on the shelf will show as MISSING afterwards. Copy is the safer default.

`PLUTO_DEBUG=1 shelf` logs drag and drop negotiation to stderr, which is the
first thing to look at when a drop does nothing.
</details>

<details>
<summary><h2>Internals</h2></summary>

# How Draugr Works
Wayland does not let an application see the pointer, or a drag, until it is over one of the application's own surfaces. That single rule shapes the whole design.

## The Edge Strip
The shelf is one layer-shell surface covering the whole screen, mapped all the time. Most of the time its input region is a 3 px strip on the edge, so it is invisible and clicks go straight through it. A drag entering that strip is an ordinary `wl_data_device.enter`. When that happens the daemon adds the panel's rectangle to the input region and slides the panel in. Only the panel takes input, so a pinned panel can sit over other windows without stealing their clicks, and the panel can be dragged anywhere because moving it just moves the input rectangle. The surface itself never changes size, so the compositor's drag focus never has to move.

The panel is translated in from the edge in `snapshot()` rather than revealed with a `Gtk.Revealer`. A revealer re-allocates its child every frame, which makes labels re-ellipsize while the panel is moving. Translating a laid-out widget avoids that.

## Information
Loading gtk4-layer-shell with `ctypes.CDLL(..., RTLD_GLOBAL)` from Python looks like it works but only intercepts part of libwayland. The daemon re-execs itself with `LD_PRELOAD` instead.

NaitreHUD keeps the focus on the panel when exclusive becomes on-demand, so there the panel goes through *none* first, and blurs behind every pixel that is not fully transparent, which with the 1% background is the whole screen, so there only a single pixel gets it.

GTK may report `drag-enter` at (0, 0). The motion event right after it has the real position, so the panel waits for that one.

## Shake Detection
On NaitreHUD, `get cursorpos` gets polled. NaitreHUD's reply also has `left_button`.

## The Tray
The tray icon is `org.kde.StatusNotifierItem` plus `com.canonical.dbusmenu`, spoken directly over GDBus. No GTK3, no appindicator library. The icon is a small pixmap drawn with cairo so it does not depend on the icon theme.

## Development
```sh
uv sync
PLUTO_DEBUG=1 uv run pluto         # drag/drop negotiation on stderr
uv run python tools/dnd_probe.py   # see what a source offers on drop
uv build                           # sdist + wheel in dist/
```

Releases: tag `vX.Y.Z` and push the tag; the GitHub workflow builds the package and publishes `pluto-shelf` to PyPI through trusted publishing (set the repository up as a trusted publisher on PyPI once, no API token needed).
</details>
