#!/usr/bin/env bash
# Apply the F2 P_SOL fallback patches from this sandbox's BPM source dir
# to the WSL BoundaryPlasmaModels package directory.
#
# Run this on the Windows side (git-bash) BEFORE running FPP cases in WSL,
# so the BPM package picked up by julia has the F2 patches.
#
# Source: this sandbox's BoundaryPlasmaModels.jl clone at
#   C:\Users\lamkuenai\projects\BoundaryPlasmaModels.jl\
# Target: WSL BoundaryPlasmaModels package at
#   /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/<rev>/
#
# Find the WSL rev with: ls /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/../.." && pwd )"

SRC_BPM="$REPO_ROOT/BoundaryPlasmaModels.jl/src"
WSL_BPM_DIR="/home/lamkuenai/.julia/packages/BoundaryPlasmaModels"

echo "[apply_f2] source: $SRC_BPM"
echo "[apply_f2] target: $WSL_BPM_DIR"

if [ ! -d "$SRC_BPM/LengyelModel" ]; then
    echo "[apply_f2] ERROR: source BPM clone not found at $SRC_BPM"
    exit 1
fi

# Find the WSL BPM package rev
WSL_REV=$(ls "$WSL_BPM_DIR" 2>/dev/null | head -1)
if [ -z "$WSL_REV" ]; then
    echo "[apply_f2] ERROR: no WSL BPM package rev found under $WSL_BPM_DIR"
    exit 1
fi

WSL_BPM="$WSL_BPM_DIR/$WSL_REV/src"
echo "[apply_f2] WSL BPM rev: $WSL_REV"
echo "[apply_f2] WSL target: $WSL_BPM"

# Sync the two files
for f in LengyelModel/Lengyel_from_dd.jl StangebyModel/Stangeby_from_dd.jl; do
    if [ -f "$SRC_BPM/$f" ]; then
        echo "[apply_f2] copying $f ..."
        cp "$SRC_BPM/$f" "$WSL_BPM/$f"
    else
        echo "[apply_f2] WARN: source file missing: $SRC_BPM/$f"
    fi
done

# Clear the WSL .ji cache for the BPM package
find "$WSL_BPM_DIR" -name '*.ji' -delete 2>/dev/null && echo "[apply_f2] cleared .ji cache"

echo "[apply_f2] done. Run a parse-check in WSL julia to verify:"
echo "  julia --startup-file=no -e 'Meta.parse(read(joinpath(\"$WSL_BPM\", \"LengyelModel/Lengyel_from_dd.jl\"), String))'"
