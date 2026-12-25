#!/usr/bin/env bash
# Removes everything install.sh installed, and returns Plasma to Breeze where one of the themes is in use.
#
#   ./uninstall.sh             personal and system-wide copies
#   ./uninstall.sh --user      only the copy in ~/.local
#   ./uninstall.sh --system    only the system-wide copy (asks for sudo)
#   --yes                      do not ask for confirmation
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$repo/theme-files.sh"
usage() { sed -n '2,7p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

user=1 system=1 yes=0
for arg in "$@"; do
    case "$arg" in
        --user) system=0 ;; --system) user=0 ;; --yes|-y) yes=1 ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
done
[ $((user + system)) -gt 0 ] || { user=1; system=1; }
br_check_host
[ "$EUID" -ne 0 ] || br_die "run this without sudo; it asks for it when needed"

mine=() shared=() packages=()
if [ $user = 1 ]; then
    mapfile -t mine < <(br_existing "$BR_USER_DATA" "$BR_USER_PLUGINS")
    [ ! -e "$BR_USER_ENV" ] || mine+=("$BR_USER_ENV")
fi
if [ $system = 1 ]; then
    mapfile -t shared < <(br_existing "$BR_SYSTEM_DATA" "$BR_SYSTEM_PLUGINS")
    if command -v pacman >/dev/null && pacman -Q "$BR_PACKAGE" >/dev/null 2>&1; then packages=("$BR_PACKAGE"); fi
fi
# A file that belongs to a package is removed by pacman, not by us
if [ ${#packages[@]} -gt 0 ]; then
    keep=()
    for p in "${shared[@]}"; do pacman -Qo "$p" >/dev/null 2>&1 || keep+=("$p"); done
    shared=("${keep[@]}")
fi

if [ $((${#mine[@]} + ${#shared[@]} + ${#packages[@]})) -eq 0 ]; then echo "Nothing to remove."; exit 0; fi
echo "This will be removed:"
[ ${#mine[@]} -eq 0 ] || printf '  %s\n' "${mine[@]}"
[ ${#shared[@]} -eq 0 ] || printf '  %s  (sudo)\n' "${shared[@]}"
[ ${#packages[@]} -eq 0 ] || printf '  package %s  (sudo)\n' "${packages[@]}"
if [ $yes = 0 ]; then
    [ -t 0 ] || br_die "pass --yes to remove without asking"
    read -rp "Continue? [y/N] " answer
    case "$answer" in y|Y|yes) ;; *) echo "Cancelled."; exit 1 ;; esac
fi

# Get the root password before changing anything, so a refusal leaves all intact
[ $((${#shared[@]} + ${#packages[@]})) -eq 0 ] || sudo -v

[ ${#mine[@]} -eq 0 ] || rm -rf -- "${mine[@]}"
[ ${#shared[@]} -eq 0 ] || sudo rm -rf -- "${shared[@]}"
[ ${#packages[@]} -eq 0 ] || sudo pacman -R --noconfirm "${packages[@]}"
br_clear_cache

# --- Put back Breeze for settings that point at a theme no longer installed ---
data_dirs=("$BR_USER_DATA"); IFS=: read -ra more <<< "${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"; data_dirs+=("${more[@]}")
gone() { # gone VALUE SUBPATH: ours, and not found in any data dir
    local d
    br_is_ours "$1" || return 1
    for d in "${data_dirs[@]}"; do [ ! -e "$d/$2" ] || return 1; done
}
if command -v kreadconfig6 >/dev/null; then
    lnf="$(br_setting kdeglobals KDE LookAndFeelPackage)"; scheme="$(br_setting kdeglobals General ColorScheme)"
    dark=0; case "$lnf$scheme" in *Dark*) dark=1 ;; esac
    if gone "$lnf" "plasma/look-and-feel/$lnf"; then
        [ $dark = 1 ] && stock=org.kde.breezedark.desktop || stock=org.kde.breeze.desktop
        echo "Switching the global theme to $stock"
        plasma-apply-lookandfeel --apply "$stock" || echo "Could not switch; choose a theme in System Settings." >&2
    fi
    # Parts can also have been chosen one by one
    scheme="$(br_setting kdeglobals General ColorScheme)"
    if gone "$scheme" "color-schemes/$scheme.colors"; then
        [ $dark = 1 ] && plasma-apply-colorscheme BreezeDark || plasma-apply-colorscheme BreezeLight
    fi
    style="$(br_setting plasmarc Theme name)"
    if gone "$style" "plasma/desktoptheme/$style"; then plasma-apply-desktoptheme default; fi
    deco="$(br_setting kwinrc org.kde.kdecoration2 theme)"
    if gone "$deco" "aurorae/themes/${deco#__aurorae__svg__}"; then
        kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
        kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
        qdbus6 org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
    fi
    if [ "$(br_setting kdeglobals WM activeFont)" = "$BR_TITLE_FONT" ] && gone BreezeRevampedLight plasma/look-and-feel/BreezeRevampedLight; then
        kwriteconfig6 --notify --file kdeglobals --group WM --key activeFont --delete
    fi
    # Plain Union can also have been pointed at our CSS
    if [ "$(br_setting kdeglobals KDE unionStyle)" = breeze-revamped ] && gone BreezeRevampedLight union/styles/breeze-revamped; then
        kwriteconfig6 --notify --file kdeglobals --group KDE --key unionStyle --delete
    fi
    if [ "$(br_setting kdeglobals KDE widgetStyle | tr '[:upper:]' '[:lower:]')" = breezerevamped ] \
        && [ ! -e "$BR_USER_PLUGINS/styles/breezerevamped.so" ] && [ ! -e "$BR_SYSTEM_PLUGINS/styles/breezerevamped.so" ]; then
        kwriteconfig6 --notify --file kdeglobals --group KDE --key widgetStyle Breeze
    fi
fi
echo "Removed. Log out and back in to finish."
