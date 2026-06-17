#!/bin/bash
# Lengyel v4 — single smoke test to confirm the setup_model patch works.
# If the smoke test shows real q_rad / q_perp / n_targets=2, run the full suite.
cd /home/lamkuenai

WSL_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
TS=$(date -u +%Y%m%d_%H%M%S)
RUN_NAME="${TS}_LENGYEL_v4_smoke_ne0_lg"
WSL_OUT="${WSL_BASE}/${RUN_NAME}"
mkdir -p "$WSL_OUT"

echo "[lengyel_v4_smoke] starting: $RUN_NAME"

CLI="/home/lamkuenai/julia_bin /home/lamkuenai/fuse_engine.jl"
CLI="$CLI --b0 4.7 --ip 8.0 --delta -0.1"
CLI="$CLI --paux 90.0 --ne-fraction 0.0 --ar-fraction 0.0"
CLI="$CLI --divertor-model lengyel --heat-spread 0.05"
CLI="$CLI --nt-h98 1.25 --nt-h98-enabled true"
CLI="$CLI --output-dir /tmp/fuse_lengyel_v4_smoke_out"

T0=$(date +%s)
$CLI > "$WSL_OUT/engine.log" 2>&1
EXIT=$?
T1=$(date +%s)
ELAPSED=$((T1 - T0))
echo "[lengyel_v4_smoke] exit=$EXIT elapsed=${ELAPSED}s"

if [ -f /tmp/fuse_result.json ]; then
    cp /tmp/fuse_result.json "$WSL_OUT/fuse_result.json"
    SIZE=$(stat -c%s "$WSL_OUT/fuse_result.json")
    echo "[lengyel_v4_smoke] saved fuse_result.json ($SIZE bytes)"
fi

# Quick verdict: did Lengyel run? model_specific_results non-empty? q_rad non-NaN?
if [ -f "$WSL_OUT/fuse_result.json" ]; then
    /home/lamkuenai/julia_bin -e '
    using JSON
    d = JSON.parsefile("'"$WSL_OUT"'/fuse_result.json")
    println("=== smoke verdict ===")
    println("divertor_status:      ", d["divertor_status"])
    println("divertor_n_targets:   ", d["divertor_n_targets"])
    println("q_perp_peak_MWm2:     ", get(d, "q_perp_peak_MWm2", "MISSING"))
    println("q_rad_MWm2:           ", get(d, "q_rad_MWm2", "MISSING"))
    println("q_parallel_omp_MWm2:  ", get(d, "q_parallel_omp_MWm2", "MISSING"))
    println("q_parallel_target_MWm2:", get(d, "q_parallel_target_MWm2", "MISSING"))
    println("zeff_up:              ", get(d, "zeff_up", "MISSING"))
    msr = get(d, "model_specific_results", [])
    println("model_specific_results count: ", length(msr))
    if !isempty(msr)
        println("first msr keys: ", collect(keys(msr[1])))
    end
    '
fi
