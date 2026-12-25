# Shared by install.sh, uninstall.sh and PKGBUILD. Sourced, not run.
# Names of everything this repository installs, so all three always agree.

BR_RETIRED=(Breeze_Revamped Breeze_RevampedDark)  # earlier non-frosted themes: only ever removed
BR_STYLES=(BreezeRevamped "${BR_RETIRED[@]}")                          # Plasma styles
BR_GLOBAL=(BreezeRevampedLight BreezeRevampedDark "${BR_RETIRED[@]}")  # global themes, decorations, colours
BR_TITLE_FONT="Noto Sans,10,-1,5,600,0,0,0,0,0,0,0,0,0,0,1"  # semi-bold window titles
BR_PACKAGE=breeze_revamped-kde-theme

BR_USER_DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
BR_USER_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
BR_USER_PLUGINS="$HOME/.local/lib/qt6/plugins"
BR_USER_ENV="$BR_USER_CONFIG/plasma-workspace/env/breeze-revamped.sh"
BR_SYSTEM_DATA=/usr/local/share
BR_SYSTEM_PLUGINS="$(qtpaths6 --plugin-dir 2>/dev/null || echo /usr/lib/qt6/plugins)"

br_die() { echo "Error: $*" >&2; exit 1; }

br_check_host() {
    [ ! -e /.flatpak-info ] || br_die "this is a Flatpak sandbox (VS Code's terminal?). Run the script from a normal terminal such as Konsole."
}

# br_paths DATA PLUGINS: every path we own under one location
br_paths() {
    local n data="$1"
    for n in "${BR_STYLES[@]}"; do printf '%s\n' "$data/plasma/desktoptheme/$n"; done
    for n in "${BR_GLOBAL[@]}"; do
        printf '%s\n' "$data/plasma/look-and-feel/$n" "$data/aurorae/themes/$n" "$data/color-schemes/$n.colors"
    done
    printf '%s\n' "$data/union/styles/breeze-revamped" "$data/kstyle/themes/breezerevamped.themerc" "$2/styles/breezerevamped.so"
}

# br_existing ...: the same list, limited to what is on disk
br_existing() {
    local p
    while IFS= read -r p; do
        if [ -e "$p" ] || [ -L "$p" ]; then printf '%s\n' "$p"; fi
    done < <(br_paths "$@")
}

# br_stage REPO WORKDIR: builds everything into WORKDIR/share and WORKDIR/styles
br_stage() {
    local repo="$1" work="$2"
    python3 "$repo/breeze-revamped/tools/generate.py" >/dev/null
    cmake -S "$repo/breeze-revamped/kstyle" -B "$work/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
    cmake --build "$work/build" -j"$(nproc)" >/dev/null
    mkdir -p "$work/share"/{union/styles,kstyle/themes} "$work/styles"
    cp -r "$repo/breeze-revamped/share/." "$work/share/"
    cp -r "$repo/breeze-revamped/union/breeze-revamped" "$work/share/union/styles/"
    cp "$repo/breeze-revamped/kstyle/breezerevamped.themerc" "$work/share/kstyle/themes/"
    cp "$work/build/breezerevamped.so" "$work/styles/"
    chmod -R u=rwX,go=rX "$work/share" "$work/styles"
}

# br_setting FILE GROUP KEY: a KDE setting, empty when unavailable
br_setting() { kreadconfig6 --file "$1" --group "$2" --key "$3" 2>/dev/null || true; }

# br_is_ours VALUE: is this one of our theme names?
br_is_ours() {
    local n v="${1#__aurorae__svg__}"
    for n in "${BR_STYLES[@]}" "${BR_GLOBAL[@]}"; do [ "$v" != "$n" ] || return 0; done
    return 1
}

# Plasma caches rendered theme graphics per theme name
br_clear_cache() {
    local n
    for n in "${BR_STYLES[@]}"; do rm -f "${XDG_CACHE_HOME:-$HOME/.cache}/plasma_theme_$n"{.kcache,_v*.kcache}; done
}
