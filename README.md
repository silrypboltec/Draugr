# Draugr
## A drop shelf for NaitreHUD

A place to put things while you're moving them. Drag something to the screen
edge, drop it, go where it needs to go, drag it back out. Works with files,
links, text and images from the browser.

## What it does

The shelf takes files, folders, text, links and images. Files and folders are
kept by reference, so nothing is copied or moved until you drag it somewhere.
Images dragged out of a browser are saved to `~/.local/share/draugr/blobs/`,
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
### As a flake input
Add Draugr to the inputs of your `flake.nix`:

```nix
inputs.draugr = {
  url = "github:silrypboltec/Draugr";
  inputs.nixpkgs.follows = "nixpkgs";
};
```

and the package to your package list, where `inputs` has to be passed to your modules (`specialArgs`, or `extraSpecialArgs` for Home Manager):

```nix
environment.systemPackages = [
  inputs.draugr.packages.${pkgs.stdenv.hostPlatform.system}.draugr
];
```

To upgrade, run `nix flake update draugr` and rebuild.

### Without a configuration
```sh
nix profile install github:silrypboltec/Draugr
```

### Without flakes
`default.nix` is the package and brings its own libraries. Run `nix profile install -f .` in a clone, or add `(pkgs.callPackage /path/to/draugr { })` to your configuration. To upgrade, pull and rebuild.

### Setup

Then the compositor side, on [NaitreHUD](https://github.com/nixpup/NaitreHUD):

```sh
draugr install
hud-msg dispatch reload_config
draugr
```

## General
Your shelves live in `~/.local/share/draugr/`.

## NaitreHUD
`draugr install` writes the following into its newly generated config file:
```md
;; AKUTEN 1
draugr, a drop shelf for Wayland. Managed by `draugr install`; edit freely.

!:< draugr_layer:layers
  ^draugr$ -> animate=off, shadow=off
>:!

!:< draugr_keys:keys
  Super + Shift + z -> run draugr toggle
>:!

!:< draugr_startup:startup
  draugr
>:!
```

And adds this **include** to your `config.AKUTEN` (if present):
```md
!:.include=draugr.AKUTEN.:!
```

If your config does not exist or is read-only, for example because Home Manager
wrote it, the line is printed for you to add yourself.

The panel is blurred if layers are (`blur_layer=1`, `blur.layers=on`).

Shaking needs `get cursorpos` on the IPC socket. On a NaitreHUD from before it
had that command, shaking does nothing, and a hotkey opens the panel at half
height instead of next to the pointer: update NaitreHUD.

A shake counts without a drag too. Set `!:=shake.enable=off=:!` if that
gets in your way. NaitreHUD does tell, no binds needed.

## Other compositors

Everything except shake detection is plain layer-shell and D-Bus, so the panel
and the tray should work on sway, river, niri and similar. Set
`!:=shake.enable=off=:!` in the config and add your own keybind for `draugr toggle`. You will not get the
blur without a compositor rule for it, so you may want to raise `panel.opacity`.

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
draugr              start the daemon
draugr toggle       open or close the panel
draugr show         open it
draugr hide         close it
draugr new          start a new shelf and keep the current one in the tray
draugr add ITEM...  put files, folders, URLs or text on the shelf from a script
draugr quit         stop the daemon
draugr config       write ~/.config/draugr/config.AKUTEN with the defaults
```

<details>
<summary><h2>Configuration</h2></summary>

`draugr config` writes `~/.config/draugr/config.AKUTEN`, unless it is already
there. It is an Akuma Tenshi file, with the same syntax as the `config.AKUTEN`
of [NaitreHUD](https://github.com/nixpup/NaitreHUD). Every option can be left
out. The daemon reads the file when it starts, so restart it
(`draugr quit && draugr`) after editing.

```
;; AKUTEN 1
# Draugr
Only the `!:` parts count, everything else is a note.

!:=accent=#c8d184=:!

!:=panel.edge=left=:!
!:=color.accent=$accent=:!
!:.font.family=JetBrains Mono, monospace.:!
```

### Syntax

| You write | It is |
|---|---|
| `!:=name=value=:!` | an option, or a variable of yours if the name has no dot |
| `!:.name=item, item.:!` | a list |
| `!:< name:sh` … `>:!` | a function: its lines are code, in `sh`, `python` or any program that reads code from its standard input |
| `$name`, `${name}` or `!:=name=:!` | the value of a variable or list, or the output of a function |
| `!:.include=colors.AKUTEN.:!` | more files, from `/`, `~/` or the folder of this file |
| `;; text` | a comment |

Inside of `!:=name=value=:!`, write `$name`. If an option is set twice, the later one counts. Functions only run if an
option uses them, and have 2 seconds. Mistakes are printed to stderr with file
and line, and that option keeps its built-in value. The blocks for keys, rules
and so on belong to NaitreHUD and do nothing here.

### Options

| Option | Built-in | Meaning |
|---|---|---|
| `panel.edge` | `right` | `right` or `left` |
| `panel.width` | `320` | logical pixels |
| `panel.height.max` | `0.7` | of the screen height; the list scrolls past this |
| `panel.strip.width` | `3` | the invisible edge strip that catches drags |
| `panel.opacity` | `0.8` | of the background; pairs with the blur rule |
| `panel.radius` | `6` | corner radius on the side facing the screen |
| `font.family` | `JetBrainsMono Nerd Font, JetBrains Mono, monospace` | the first one installed is used |
| `font.size` | `12` | pixels |
| `animation.duration` | `180` | milliseconds to open or close |
| `close.delay` | `1200` | close this many milliseconds after the pointer leaves |
| `close.delay.drop` | `2500` | the same after a drop |
| `drag.out.action` | `copy` | `copy`: targets always copy. `move`: the target may move the file; the shelf item then points nowhere |
| `drag.out.remove` | `off` | `on`: items leave the shelf after a drag-out (Ctrl-drag keeps them) |
| `shake.enable` | `on` | shake to summon (Hyprland, Mango, NaitreHUD) |
| `shake.requires.grab` | `on` | only while the left button is held |
| `shake.reversals` | `4` | direction changes needed |
| `shake.travel` | `40` | minimum pixels per leg |
| `shake.window` | `600` | milliseconds the whole shake has to fit in |
| `color.background` | `#201b14` | |
| `color.surface` | `#2e271d` | not used yet |
| `color.text` | `#e8e0d0` | |
| `color.muted` | `#9c917c` | secondary text |
| `color.dim` | `#6f6655` | hints, the drag handle |
| `color.accent` | `#c8d184` | selection, drop target |
| `color.danger` | `#ff2a54` | delete, remove |
| `color.border` | `#4a4234` | |

A few notes:

The built-in shake values apply when the options are left out, and are
deliberately stiff. The file that `draugr config` writes has looser ones
(`1`, `10` and `100`). If a shake never fires for you, lower `shake.reversals`.
If it fires when you did not mean it, raise `shake.travel`.

`drag.out.action` as `move` offers the move action too. Hyprland picks move
whenever it is offered, so Thunar and friends will move the file, and the item
on the shelf will show as MISSING afterwards. Copy is the safer default.

`DRAUGR_DEBUG=1 draugr` logs drag and drop negotiation to stderr, which is the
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
</details>
