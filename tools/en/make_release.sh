#!/usr/bin/env bash
# Builds the release assets for players from a finished build. Maintainers only.
#
# Input (in $PAWA_ROOT, created by SETUP_WORKSPACE.py + the build):
#   originals:  main  RES00.RDB  RES00.RDI  RES10.RDB
#   built:      inject_out/main-built  repack_out/RES00.RDB  repack_out/RES00.RDI  repack_out/RES10.RDB
# Output (dist/<version>/ in the repo, ignored by git):
#   pawapuro2024-en_{main,RES00.RDB,RES00.RDI,RES10.RDB}.xdelta
#   pawapuro2024-en_tools.zip   (apply_patch.bat, apply_patch.sh, xdelta3.exe, LICENSE)
#   SHA256SUMS                  (release assets)  ·  PATCHED_MD5.txt (expected patched files)
# Every patch is decoded again and compared byte for byte with the built file.
# GitHub limit: each release asset must be < 2 GiB.
#
# Usage:  PAWA_ROOT=~/pawa/ws tools/en/make_release.sh v0.1.0-alpha
set -euo pipefail

VERSION="${1:?usage: PAWA_ROOT=<workspace> $0 <version>}"
: "${PAWA_ROOT:?set PAWA_ROOT to the build workspace}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DIST="$REPO/dist/$VERSION"
P="pawapuro2024-en"
LIMIT=$((2 * 1024 * 1024 * 1024))

command -v xdelta3 >/dev/null || { echo "xdelta3 not found" >&2; exit 1; }
command -v zip >/dev/null     || { echo "zip not found" >&2; exit 1; }

built_of() {
  if [ "$1" = main ]; then echo "$PAWA_ROOT/inject_out/main-built"
  else echo "$PAWA_ROOT/repack_out/$1"; fi
}

mkdir -p "$DIST"
: > "$DIST/PATCHED_MD5.txt"
for f in main RES00.RDI RES10.RDB RES00.RDB; do
  src="$PAWA_ROOT/$f"; dst="$(built_of "$f")"; out="$DIST/${P}_$f.xdelta"
  [ -f "$src" ] || { echo "missing original: $src" >&2; exit 1; }
  [ -f "$dst" ] || { echo "missing build output: $dst" >&2; exit 1; }
  echo "[encode] $f"
  xdelta3 -B 268435456 -e -S none -f -s "$src" "$dst" "$out"
  echo "[verify] $f"
  tmp="$(mktemp "$DIST/.roundtrip.XXXXXX")"
  xdelta3 -B 268435456 -d -f -s "$src" "$out" "$tmp"
  cmp -s "$tmp" "$dst" || { rm -f "$tmp"; echo "round trip FAILED for $f" >&2; exit 1; }
  rm -f "$tmp"
  size=$(wc -c < "$out")
  [ "$size" -lt "$LIMIT" ] || { echo "$out is >= 2 GiB: GitHub will reject it" >&2; exit 1; }
  echo "  $(basename "$out")  $((size / 1024 / 1024)) MB"
  echo "$(md5sum "$dst" | cut -d' ' -f1)  $f" >> "$DIST/PATCHED_MD5.txt"
done

echo "[zip] tools"
stage="$(mktemp -d)"
cp "$REPO/patch/apply_patch.bat" "$REPO/patch/apply_patch.sh" "$REPO/patch/xdelta3.exe" "$REPO/LICENSE" "$stage/"
chmod +x "$stage/apply_patch.sh"
rm -f "$DIST/${P}_tools.zip"
(cd "$stage" && zip -q -X "$DIST/${P}_tools.zip" apply_patch.bat apply_patch.sh xdelta3.exe LICENSE)
rm -rf "$stage"

(cd "$DIST" && sha256sum ${P}_* > SHA256SUMS)
echo
echo "Release assets in $DIST:"
ls -lh "$DIST"
cat <<EOF

Next: create the release on GitHub and upload every file in $DIST, for example
  gh release create $VERSION $DIST/* --prerelease --title "$VERSION" --notes-file <notes.md>
EOF
