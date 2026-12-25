#!/usr/bin/env bash
# Installs the Breeze Revamped theme (light and dark), replacing any earlier version.
#
#   ./install.sh             ask where to install
#   ./install.sh --user      only for you, in ~/.local (no root)
#   ./install.sh --system    for all users, in /usr/local/share (asks for sudo)
#   --apply NAME             also switch to it: light or dark
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$repo/theme-files.sh"
usage() { sed -n '2,7p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

scope="" apply=""
while [ $# -gt 0 ]; do
    case "$1" in
        --user|--system) scope="${1#--}" ;;
        --apply)
            case "${2:-}" in
                light) apply=BreezeRevampedLight ;; dark) apply=BreezeRevampedDark ;;
                *) usage >&2; exit 2 ;;
            esac
            shift ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

br_check_host
if [ -z "$scope" ]; then
    [ -t 0 ] || br_die "choose --user or --system"
    read -rp "Install for [1] only you or [2] all users? [1] " answer
    case "$answer" in ""|1) scope=user ;; 2) scope=system ;; *) br_die "please answer 1 or 2" ;; esac
fi
[ "$EUID" -ne 0 ] || br_die "run this without sudo; --system asks for it when copying files"
for tool in cmake make c++ python3; do
    command -v "$tool" >/dev/null || br_die "missing $tool (Arch: sudo pacman -S --needed base-devel cmake python)"
done

if [ "$scope" = system ]; then
    as=(sudo) data="$BR_SYSTEM_DATA" plugins="$BR_SYSTEM_PLUGINS"
    ! pacman -Q "$BR_PACKAGE" >/dev/null 2>&1 || br_die "the package $BR_PACKAGE is installed; remove it first with ./uninstall.sh"
else
    as=() data="$BR_USER_DATA" plugins="$BR_USER_PLUGINS"
fi

echo "Building..."
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
br_stage "$repo" "$work"

echo "Installing to $data..."
mapfile -t previous < <(br_existing "$data" "$plugins" | grep -v '\.so$' || true)
[ ${#previous[@]} -eq 0 ] || "${as[@]}" rm -rf -- "${previous[@]}"
"${as[@]}" mkdir -p "$data" "$plugins/styles"
"${as[@]}" cp -r --no-preserve=ownership "$work/share/." "$data/"
# install(1) replaces the plugin file, so apps already using the old one keep running
"${as[@]}" install -m755 "$work/styles/breezerevamped.so" "$plugins/styles/breezerevamped.so"

if [ "$scope" = user ]; then
    mkdir -p "$(dirname "$BR_USER_ENV")"
    cat > "$BR_USER_ENV" <<EOF
# Lets Qt find the Breeze Revamped widget style (added by its install.sh)
export QT_PLUGIN_PATH="$plugins\${QT_PLUGIN_PATH:+:\$QT_PLUGIN_PATH}"
EOF
elif [ -n "$(br_existing "$BR_USER_DATA" "$BR_USER_PLUGINS")" ]; then
    echo "Note: you also have a personal copy, which takes priority. Remove it with ./uninstall.sh --user"
fi
br_clear_cache

[ -e "$BR_SYSTEM_PLUGINS/styles/UnionWidgetsStyle.so" ] || echo "Note: Union is missing, so apps will use Breeze controls (Arch: sudo pacman -S union)"

# Whoever still uses one of the retired themes moves to its replacement
if [ -z "$apply" ]; then
    case "$(br_setting kdeglobals KDE LookAndFeelPackage)" in
        Breeze_Revamped) apply=BreezeRevampedLight ;; Breeze_RevampedDark) apply=BreezeRevampedDark ;;
    esac
fi
if [ -n "$apply" ]; then
    # The style may be new to this session, and Plasma skips styles it cannot find
    export QT_PLUGIN_PATH="$plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
    plasma-apply-lookandfeel --apply "$apply"
    # Global themes leave these two alone, yet plain "Union" lacks our menus and selections
    kwriteconfig6 --notify --file kdeglobals --group KDE --key widgetStyle BreezeRevamped
    if [ -z "$(br_setting kdeglobals WM activeFont)" ]; then
        kwriteconfig6 --notify --file kdeglobals --group WM --key activeFont "$BR_TITLE_FONT"
    fi
    qdbus6 org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
fi
cat <<'EOF'
Done. Choose Breeze Revamped Light or Dark in System Settings > Global Theme.
Log out and back in so running apps and the panel load this version.
EOF
