#!/usr/bin/env bash
# Pawapuro 2024-2025 (Switch) English fan translation — patch applier (Linux / macOS)
#
# Put in the same folder as this script:
#   - your 4 original files (game update v1.15.0): main, RES00.RDB, RES00.RDI, RES10.RDB
#   - the 4 pawapuro2024-en_*.xdelta files from the release
# Requires xdelta3:  apt install xdelta3 | dnf install xdelta | brew install xdelta
set -euo pipefail
cd "$(dirname "$0")"

PREFIX="pawapuro2024-en"
OUT="Pawapuro2024-EN"
FILES=(main RES00.RDI RES10.RDB RES00.RDB)

expected_md5() {
  case "$1" in
    main)      echo 9164c7dc613bc2a447582ccee64c2256 ;;
    RES00.RDB) echo 46ccf287fd62e9e2d51b193e788555a0 ;;
    RES00.RDI) echo 3642336a108111be55a6851d3f2328db ;;
    RES10.RDB) echo f31f0418f0d6096d848fde10511c0878 ;;
  esac
}

md5_of() {
  if command -v md5sum >/dev/null 2>&1; then md5sum "$1" | cut -d' ' -f1
  else md5 -q "$1"; fi
}

dest_of() {
  if [ "$1" = main ]; then echo "$OUT/exefs/main"; else echo "$OUT/romfs/cdvdroot/$1"; fi
}

fail() { echo; echo "ERROR: $*" >&2; exit 1; }

echo "============================================================"
echo " Pawapuro 2024-2025 (Switch) - English fan translation"
echo "============================================================"

command -v xdelta3 >/dev/null 2>&1 || fail "xdelta3 not found. Install it:
  Debian/Ubuntu: sudo apt install xdelta3
  Fedora:        sudo dnf install xdelta
  macOS:         brew install xdelta"

for f in "${FILES[@]}"; do
  [ -f "$f" ] || fail "'$f' not found. Put your 4 original game files next to this script."
  [ -f "${PREFIX}_$f.xdelta" ] || fail "'${PREFIX}_$f.xdelta' not found. Download all 4 .xdelta files from the release."
done

echo
echo "[check] Verifying your original files (RES00.RDB takes a while)..."
for f in "${FILES[@]}"; do
  got=$(md5_of "$f")
  if [ "$got" != "$(expected_md5 "$f")" ]; then
    fail "MD5 mismatch for '$f'.
  expected $(expected_md5 "$f")
  got      $got
This patch needs a dump of game update v1.15.0 ('main' must come from the update's ExeFS)."
  fi
  echo "  OK  $f"
done

mkdir -p "$OUT/exefs" "$OUT/romfs/cdvdroot"
n=0
for f in "${FILES[@]}"; do
  n=$((n + 1))
  echo "[$n/4] Patching $f..."
  opts=()
  [ "$f" = RES00.RDB ] && opts=(-B 268435456)   # 256 MB source window, required for the 6.6 GB file
  xdelta3 ${opts[@]+"${opts[@]}"} -d -f -s "$f" "${PREFIX}_$f.xdelta" "$(dest_of "$f")" \
    || fail "patching '$f' failed (corrupt download or not enough disk space)."
done

cat <<EOF

============================================================
 Done. Created folder: $OUT/

 Eden / yuzu-based:  right-click the game > Open Mod Data Location,
                     copy the whole '$OUT' folder there.
 Ryujinx-based:      right-click the game > Open Mods Directory,
                     copy the whole '$OUT' folder there.
 Switch (Atmosphere, exFAT SD card): copy the CONTENTS of '$OUT'
                     (exefs and romfs) to
                     /atmosphere/contents/0100d1c01c194000/
============================================================
EOF
