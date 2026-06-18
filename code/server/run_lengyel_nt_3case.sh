#!/bin/bash
# Canonical 3-case Lengyel/NT suite for FPP-style negative-triangularity machines.
#
# Scope (per user direction 2026-06-18):
#   - Shape:  Negative Triangularity only (delta < 0)
#   - Model:  Lengyel only (Stangeby abandoned — does not respond to impurity in BPM wMW3T)
#   - Cases:  3 (unseeded, Ne 2%, Ar 0.5%)
#
# Inputs: B0=4.7T, Ip=8.0MA, kappa=1.85, delta=-0.1, Paux=90MW, NT-H98=1.25
# Engine: code/server/fuse_engine.jl (current checkout — v6d.6f on wip branch has F1+F3 patches)
# Output: <TS>_LENGYEL_NT_3case/ in $OUT_BASE
# Server: fuse_server on 127.0.0.1:8080 (consumes /tmp/fuse_result.json)
#
# Usage:
#   bash code/server/run_lengyel_nt_3case.sh
#   OUT_BASE=/some/path bash code/server/run_lengyel_nt_3case.sh
set -e
cd /home/lamkuenai

# v6d.6j provenance — read from git if available, fall back to env override.
ENGINE=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl
OUT_BASE=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs
PROJ=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt

# Try to derive provenance from git; fall back to defaults so the runner
# works even outside the git repo.
COMMIT_SHA=$(git -C "$PROJ" rev-parse --short HEAD 2>/dev/null || echo "unknown")
ENGINE_TAG=$(git -C "$PROJ" describe --tags --exact-match 2>/dev/null || echo "v6d.6j-dev")
BUNDLE_VERSION="v1.0.0"
export COMMIT_SHA ENGINE_TAG BUNDLE_VERSION

TS=$(date -u +%Y%m%d_%H%M%S)
WSL_OUT_BASE="${OUT_BASE}/${TS}_LENGYEL_NT_3case"
mkdir -p "$WSL_OUT_BASE"

run_case() {
    local TAG=$1
    local NE_FRAC=$2
    local AR_FRAC=$3
    local BULK_IMP=$4
    local OUT_DIR="/tmp/fuse_v6_${TAG}"
    local LOG="${WSL_OUT_BASE}/${TAG}.log"
    echo "=== [v6] ${TAG} ne=${NE_FRAC} ar=${AR_FRAC} bulk=${BULK_IMP} ==="
    rm -f /tmp/fuse_result.json
    /home/lamkuenai/julia_bin "$ENGINE" \
        --b0 4.7 --ip 8.0 --delta -0.1 \
        --paux 90.0 --ne-fraction "${NE_FRAC}" --ar-fraction "${AR_FRAC}" \
        --bulk-impurity "${BULK_IMP}" \
        --divertor-model lengyel --heat-spread 0.05 \
        --nt-h98 1.25 --nt-h98-enabled true \
        --output-dir "${OUT_DIR}" > "$LOG" 2>&1
    local EXIT=$?
    echo "[v6] ${TAG} exit=${EXIT}"
    if [ -f /tmp/fuse_result.json ]; then
        cp /tmp/fuse_result.json "${WSL_OUT_BASE}/${TAG}.json"
        local SIZE=$(stat -c%s "${WSL_OUT_BASE}/${TAG}.json")
        echo "[v6] ${TAG} saved ${TAG}.json (${SIZE} bytes)"
    else
        echo "[v6] ${TAG} MISSING /tmp/fuse_result.json — see ${LOG}"
    fi
    # Quick verdict print
    if [ -f "${WSL_OUT_BASE}/${TAG}.json" ]; then
        /home/lamkuenai/julia_bin -e '
        using JSON
        d = JSON.parsefile("'"${WSL_OUT_BASE}/${TAG}.json"'")
        println("--- '"${TAG}"' verdict ---")
        println("  divertor_status               : ", d["divertor_status"])
        println("  divertor_n_targets            : ", d["divertor_n_targets"])
        println("  q_perp_peak_MWm2              : ", d["q_perp_peak_MWm2"])
        println("  q_rad_MWm2                    : ", d["q_rad_MWm2"])
        println("  q_parallel_omp_MWm2           : ", d["q_parallel_omp_MWm2"])
        println("  q_parallel_target_MWm2        : ", d["q_parallel_target_MWm2"])
        println("  zeff_up                       : ", d["zeff_up"])
        println("  lambda_target_m               : ", d["lambda_target_m"])
        println("  f_pol_projection              : ", d["f_pol_projection"])
        println("  f_perp_projection             : ", d["f_perp_projection"])
        println("  model_specific_results count  : ", length(d["model_specific_results"]))
        println("  model_specific_capture_status : ", d["model_specific_capture_status"])
        println("  H98_achieved                  : ", d["H98_achieved"])
        println("  H98_status                    : ", d["H98_status"])
        println("  H98_target                    : ", d["H98_target"])
        println("  energy_balance_status         : ", d["energy_balance_status"])
        println("  prad_tot_source               : ", d["prad_tot_source"])
        println("  |Prad_tot|/Pheat              : ", round(abs(d["Prad_tot_MW"])/d["Pheat_MW"], digits=3))
        println("  Pheat / Paux / Pfus (MW)      : ", d["Pheat_MW"], " / ", d["Paux_EFL_MW"], " / ", d["Pfus_MW"])
        println("  Q                             : ", d["Q"])
        # SOL-side detachment check (Block A): if q_rad and q_parallel_omp are
        # both finite, report the q_rad/q_parallel_omp ratio.
        if isfinite(d["q_rad_MWm2"]) && isfinite(d["q_parallel_omp_MWm2"]) && d["q_parallel_omp_MWm2"] > 0
            println("  q_rad / q_parallel_omp        : ", round(d["q_rad_MWm2"]/d["q_parallel_omp_MWm2"], digits=3))
        else
            println("  q_rad / q_parallel_omp        : NaN (one or both not finite)")
        end
        '
    fi
    echo
}

run_case ne0   0.0  0.0  Ne
run_case ne2p  0.02 0.0  Ne
run_case ar0p5 0.0  0.005 Ne
echo "[v6] all 3 cases complete. Output dir: ${WSL_OUT_BASE}"
