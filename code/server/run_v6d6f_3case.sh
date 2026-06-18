#!/usr/bin/env bash
# Run the 3-case Lengyel suite on the v6d.6f engine.
#
# Cases: ne0 (unseeded), ne2p (Ne 2%), ar0p5 (Ar 0.5%)
# δ = -0.1 (negative triangularity, FPP NT configuration)
# B0 = 4.7 T, Ip = 8.0 MA, Paux = 90 MW
#
# Output: <TS>_LENGYEL_v6d6f_3case/ in $OUTPUT_DIR (default: ./outputs)
# Engine: code/server/fuse_engine.jl (must be v6d.6f — with F1 patch)
# BPM: BoundaryPlasmaModels.jl/src/ must have F2 patches
# Server: fuse_server on 127.0.0.1:8080 (set $FUSE_SERVER_URL)
#
# Usage: bash code/server/run_v6d6f_3case.sh
#   or: OUTPUT_DIR=/some/path bash code/server/run_v6d6f_3case.sh

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/../.." && pwd )"
cd "$REPO_ROOT"

OUTPUT_DIR="${OUTPUT_DIR:-$REPO_ROOT/outputs}"
ENGINE="${ENGINE:-$SCRIPT_DIR/fuse_engine.jl}"
SERVER_URL="${FUSE_SERVER_URL:-http://127.0.0.1:8080}"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUTPUT_DIR/${TS}_LENGYEL_v6d6f_3case"
mkdir -p "$RUN_DIR"
echo "Output: $RUN_DIR"

# Sanity checks
if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    exit 1
fi

if ! grep -q "v6d.6f" "$ENGINE"; then
    echo "WARNING: engine at $ENGINE does not have v6d.6f marker (F1 patch?)"
    echo "Continuing anyway..."
fi

# Verify F2 patches in BPM source
for f in "BoundaryPlasmaModels.jl/src/LengyelModel/Lengyel_from_dd.jl" \
         "BoundaryPlasmaModels.jl/src/StangebyModel/Stangeby_from_dd.jl"; do
    if [ -f "$REPO_ROOT/$f" ]; then
        if grep -q "p_sol_efl = IMAS.power_sol" "$REPO_ROOT/$f"; then
            echo "F2 marker OK: $f"
        else
            echo "WARNING: F2 marker missing in $f"
        fi
    else
        echo "ERROR: BPM file missing: $REPO_ROOT/$f"
        exit 1
    fi
done

# Run 3 cases
CASES=("ne0:0.0:0.0" "ne2p:0.02:0.0" "ar0p5:0.0:0.005")

for case in "${CASES[@]}"; do
    IFS=':' read -r name ne_frac ar_frac <<< "$case"
    echo
    echo "=== Case: $name (ne=$ne_frac, ar=$ar_frac) ==="

    # Call the engine (replace this with the actual engine invocation pattern
    # from run_v6_3case.sh once you have one)
    if command -v julia >/dev/null 2>&1; then
        julia --startup-file=no -e "
            ENV[\"FUSE_ENGINE_PATH\"] = \"$ENGINE\"
            ENV[\"FUSE_SERVER_URL\"] = \"$SERVER_URL\"
            ENV[\"FUSE_CASE\"] = \"$name\"
            ENV[\"FUSE_NE_FRAC\"] = \"$ne_frac\"
            ENV[\"FUSE_AR_FRAC\"] = \"$ar_frac\"
            ENV[\"FUSE_OUTPUT_DIR\"] = \"$RUN_DIR\"
            include(\"$ENGINE\")
        " 2>&1 | tee "$RUN_DIR/${name}.log"
    else
        echo "ERROR: julia not on PATH"
        exit 1
    fi
done

echo
echo "=== v6d.6f 3-case run complete ==="
echo "Output: $RUN_DIR"
ls -la "$RUN_DIR"
