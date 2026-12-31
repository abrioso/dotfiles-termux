#!/usr/bin/env bash
# export-packages.sh — Regenerate packages.txt from the packages installed in Termux
# Usage: scripts/export-packages.sh
#
# Writes the manually installed (non-automatic) packages to packages.txt in the
# repository root, sorted and one per line, excluding the Termux bootstrap core.
#
# Termux marks every bootstrap package as "manually installed" (see
# termux-packages#17899), so apt-mark's manual list still contains the core that a
# fresh Termux always brings; we drop that core so packages.txt tracks only the
# explicitly installed additions. Review the diff before committing.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
PKG_FILE="$REPO_DIR/packages.txt"

# Termux bootstrap core: always present on a fresh install, never tracked.
# Each name is excluded regardless of apt-mark status.
BOOTSTRAP_CORE=(
    apt bash ca-certificates command-not-found dash debianutils dpkg ed
    gpgv ncurses pkg-config readline resolv-conf termux-am termux-am-socket
    termux-exec termux-keyring termux-licenses termux-tools util-linux zlib
)

case "${1:-}" in
    --help|-h)
        sed -n '2,6p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
esac

if ! command -v pkg >/dev/null 2>&1; then
    echo "This script must run inside Termux (pkg not found)." >&2
    exit 1
fi

command -v apt-mark >/dev/null 2>&1 || {
    echo "apt-mark not found; cannot list manually installed packages." >&2
    exit 1
}

# Build the list in a temporary file so a failing pipeline never truncates packages.txt
TMP_FILE="$(mktemp "$REPO_DIR/.packages.txt.XXXXXX")"
trap 'rm -f "$TMP_FILE"' EXIT

# Manually installed packages (apt-mark showmanual excludes automatic deps),
# minus the bootstrap core, sorted and deduplicated.
CORE_PATTERNS=()
for core in "${BOOTSTRAP_CORE[@]}"; do
    CORE_PATTERNS+=(-e "$core")
done

apt-mark showmanual 2>/dev/null \
    | grep -vxF "${CORE_PATTERNS[@]}" \
    | sort -u > "$TMP_FILE"

if [ ! -s "$TMP_FILE" ]; then
    echo "No installed packages found; packages.txt left unchanged." >&2
    exit 1
fi

mv "$TMP_FILE" "$PKG_FILE"
printf '[ OK ] Wrote %s packages to %s\n' "$(wc -l < "$PKG_FILE")" "$PKG_FILE"
