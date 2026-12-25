# Breeze Revamped

A light and dark theme for KDE Plasma 6, with one-colour windows, folder tabs, floating rounded menus and soft accent highlights.

![Light theme: Dolphin with a selected folder, and the volume popup with folder tabs](screenshots/desktop-light.webp)

![Dark theme: Dolphin with a selected folder, and the volume popup with folder tabs](screenshots/desktop-dark.webp)

## Credits

The design is based on the work of **[@veggero](https://x.com/veggero)** on X, who shared the mockups this theme recreates in **[this post](https://x.com/veggero/status/2135078500180902199)**. All credit for the look goes to him. This is an independent recreation, not an official release of his design.

## More screenshots

| | Light | Dark |
|---|---|---|
| **Start menu** | ![Start menu, light](screenshots/start-menu-light.webp) | ![Start menu, dark](screenshots/start-menu-dark.webp) |
| **Right-click menu** | ![Right-click menu, light](screenshots/context-menu-light.webp) | ![Right-click menu, dark](screenshots/context-menu-dark.webp) |

## Install

You need Plasma 6, CMake, make, a C++20 compiler, Python 3 and [Union](https://invent.kde.org/plasma/union), which draws the application controls. On Arch Linux:

```sh
sudo pacman -S --needed base-devel cmake python union
```

Then, from a normal terminal such as Konsole:

```sh
git clone https://github.com/niruxx/Breeze-Revamped.git
cd Breeze-Revamped
./install.sh --user --apply dark    # or: light
```

Log out and back in so the panel and running apps pick it up.

- Use `--system` instead of `--user` to install for everyone (asks for your password).
- Leave out `--apply` to only install, then choose **Breeze Revamped Light** or **Dark** in System Settings > Global Theme.

## Uninstall

```sh
./uninstall.sh
```

This removes the theme and switches Plasma back to Breeze if the theme is in use.

## Customise

The theme follows your accent colour. To match it to your wallpaper, choose *From current wallpaper* for the accent colour in System Settings > Colors.

To change the theme itself, see the [notes on how it is built](breeze-revamped/README.md).

## Licence

The code is GPL-3.0-or-later. The Union CSS is BSD-2-Clause.
