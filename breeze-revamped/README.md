# Breeze Revamped

A Plasma 6 theme with one-colour windows, folder tabs and soft accent selections, in light and dark. Controls follow the system accent colour, so *Accent colour: From current wallpaper* recolours popups, sliders, selections and headers together.

## Install

Use `install.sh` and `uninstall.sh` in the repository root. Building needs CMake, make, a C++20 compiler and Python 3, and the controls need [Union](https://invent.kde.org/plasma/union).

## Parts

| Path | What it does |
|---|---|
| `tools/generate.py` | Design tokens, and the generator for the Plasma Style, window decorations, colour schemes and global themes (written to `share/`) |
| `union/breeze-revamped/` | CSS for application controls. Edit `tokens.css` and `revamped.css`; `breeze/` is an unmodified upstream copy |
| `kstyle/` | Small Qt style that wraps Union and paints context menus, Dolphin selections and QtQuick rows |

## Good to know

- Title bar, tool bar and page share one colour per scheme (`view`, `window` and `header` in `generate.py`). Keep them equal.
- Panel buttons are `tasks()`, `pager()` and the `south`/`east`/`west` part of `tabbar()` in `generate.py`: soft translucent accent (`SOFT`) with square corners (`R_BUTTON`) when active, a short accent line when running, a neutral tile on hover.
- Highlights in the application menu and other popups are `viewitem()`, in the same soft accent. Plasma fades them to 60% while the pointer or keyboard focus is elsewhere.
- Kickoff's footer tabs use the same graphic as open panel widgets, so they look the same.
- With the panel opacity on *Adaptive*, Plasma makes the panel solid when a window touches it. Choose *Translucent* to keep the wallpaper tint.
- Use the application style *Breeze Revamped*, not *Union*: plain Union has the CSS, but not what `kstyle/` paints.
- The caption pill on selected files uses a private Dolphin function. If Dolphin changes it, selections fall back to solid accent.
- Application context menus (panel, shadow, separators) are drawn in `frostedstyle.cpp`; menus in QtQuick apps come from `revamped.css`.
- The title bar tint belongs to the Light or Dark decoration. With another colour scheme, title bar and tool bar will not match.
- Square bottom window corners can be rounded with [KDE-Rounded-Corners](https://github.com/matinlotfali/KDE-Rounded-Corners), radius 11.

The code is GPL-3.0-or-later; the Union CSS is BSD-2-Clause.
